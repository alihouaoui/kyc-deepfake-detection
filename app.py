"""
Interface locale : on dépose une image, le modèle dit VRAI ou FAUX + carte de chaleur Grad-CAM.

Lancer :  .venv/bin/python app.py            -> dima806 + CommunityForensics, le plus méfiant des deux (recommandation)
          .venv/bin/python app.py --seul     -> dima806 seul
          .venv/bin/python app.py --local    -> ton EfficientNet (effnet_b0_best.pt + classes.json)
Puis ouvrir http://localhost:5050
"""
import argparse
import base64
import io
import json
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from flask import Flask, jsonify, request, send_file
from PIL import Image
from torch import nn

HERE = Path(__file__).parent
HF_MODEL = "dima806/deepfake_vs_real_image_detection"


# ------------------------------------------------------------------ backends
class HFViT:
    """ViT Hugging Face. Grad-CAM sur les tokens de la dernière couche (grille 14×14)."""

    def __init__(self, model_id=HF_MODEL):
        from transformers import AutoImageProcessor, AutoModelForImageClassification
        self.proc = AutoImageProcessor.from_pretrained(model_id)
        self.model = AutoModelForImageClassification.from_pretrained(model_id).eval()
        self.classes = [self.model.config.id2label[i] for i in range(len(self.model.config.id2label))]
        self.name = model_id
        self.trained = True
        self._s = {}
        layer = self.model.vit.encoder.layer[-1].layernorm_before
        layer.register_forward_hook(lambda m, i, o: self._s.__setitem__("act", o))
        layer.register_full_backward_hook(lambda m, gi, go: self._s.__setitem__("grad", go[0]))

    def forward(self, img):
        x = self.proc(images=img, return_tensors="pt")["pixel_values"]
        return self.model(pixel_values=x).logits

    def cam(self):
        a, g = self._s["act"][0, 1:], self._s["grad"][0, 1:]  # on retire le token CLS
        side = int(a.shape[0] ** 0.5)
        c = F.relu((g.mean(0) * a).sum(-1)).reshape(side, side)
        return c


class LocalEffNet:
    """EfficientNet-B0 entraîné avec train.py."""

    def __init__(self):
        from torchvision import models, transforms
        w, c = HERE / "effnet_b0_best.pt", HERE / "classes.json"
        self.model = models.efficientnet_b0(weights=None)
        self.model.classifier[1] = nn.Linear(self.model.classifier[1].in_features, 2)
        self.trained = w.exists()
        if self.trained:
            self.model.load_state_dict(torch.load(w, map_location="cpu"))
        self.model.eval()
        self.classes = json.loads(c.read_text()) if c.exists() else ["fake", "real"]
        self.name = "EfficientNet-B0 local" + ("" if self.trained else " (NON entraîné)")
        self.prep = transforms.Compose([
            transforms.Resize((224, 224)), transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])])
        self._s = {}
        t = self.model.features[-1]
        t.register_forward_hook(lambda m, i, o: self._s.__setitem__("act", o))
        t.register_full_backward_hook(lambda m, gi, go: self._s.__setitem__("grad", go[0]))

    def forward(self, img):
        return self.model(self.prep(img).unsqueeze(0))

    def cam(self):
        w = self._s["grad"].mean((2, 3), keepdim=True)
        return F.relu((w * self._s["act"]).sum(1))[0]


# ------------------------------------------------------------------ analyse
def jet(x):
    r = np.clip(1.5 - np.abs(4 * x - 3), 0, 1)
    g = np.clip(1.5 - np.abs(4 * x - 2), 0, 1)
    b = np.clip(1.5 - np.abs(4 * x - 1), 0, 1)
    return (np.stack([r, g, b], -1) * 255).astype(np.uint8)


def to_b64(img):
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


class SecondDetector:
    """CommunityForensics : sortie unique sigmoïde = probabilité 'faux'. Combiné à dima806 (recommandation)."""
    MODEL = "buildborderless/CommunityForensics-DeepfakeDet-ViT"

    def __init__(self):
        from transformers import AutoImageProcessor, AutoModelForImageClassification
        self.proc = AutoImageProcessor.from_pretrained(self.MODEL)
        self.model = AutoModelForImageClassification.from_pretrained(self.MODEL).eval()

    @torch.no_grad()
    def p_fake(self, img):
        x = self.proc(images=img, return_tensors="pt")["pixel_values"]
        return torch.sigmoid(self.model(pixel_values=x).logits[0, 0]).item()


def threshold(second):
    """Avec la combinaison : seuil qui n'envoie en revue que 0,1 % des images réelles du test (results/seuil.json).
    Sinon : 0,5."""
    f = HERE / "results" / "seuil.json"
    return json.loads(f.read_text())["seuil_max_publics"] if (second and f.exists()) else 0.5


def analyse(backend, img, second=None):
    fake_idx = next((i for i, c in enumerate(backend.classes) if "fake" in c.lower()), 0)
    backend.model.zero_grad()
    logits = backend.forward(img)
    probs = torch.softmax(logits, 1)[0].detach()
    # la carte de chaleur explique toujours la classe 'faux' du premier détecteur
    logits[0, fake_idx].backward()
    cam = backend.cam().detach()
    cam = cam / (cam.max() + 1e-8)
    cam = F.interpolate(cam[None, None], size=img.size[::-1], mode="bilinear", align_corners=False)[0, 0].numpy()
    overlay = Image.blend(img, Image.fromarray(jet(cam)), 0.45)
    p1 = probs[fake_idx].item()
    p2 = second.p_fake(img) if second else None
    p = max(p1, p2) if p2 is not None else p1  # on garde le plus méfiant des deux
    return {
        "verdict": "FAUX" if p >= threshold(second) else "VRAI",
        "p_fake": round(p, 6),
        "seuil": threshold(second),
        "detail": {"dima806": round(p1, 4), **({"CommunityForensics": round(p2, 4)} if p2 is not None else {})},
        "heatmap": to_b64(overlay),
    }


# ------------------------------------------------------------------ web
def make_app(backend, second=None):
    app = Flask(__name__)

    @app.get("/")
    def index():
        return send_file(HERE / "index.html")

    @app.get("/simulateur")
    def simulateur():
        return send_file(HERE / "simulateur.html")

    @app.get("/params.json")
    def params():
        return send_file(HERE / "params.json")

    @app.get("/results/roc.json")
    def roc():
        return send_file(HERE / "results" / "roc.json")

    @app.get("/status")
    def status():
        name = backend.name + (" + " + second.MODEL + " (le plus méfiant des deux)" if second else "")
        return jsonify(trained=backend.trained, classes=backend.classes, model=name)

    @app.post("/predict")
    def predict():
        f = request.files.get("image")
        if not f:
            return jsonify(error="aucune image reçue"), 400
        try:
            img = Image.open(f.stream).convert("RGB")
        except Exception:
            return jsonify(error="fichier illisible (formats : jpg, png, webp…)"), 400
        img.thumbnail((768, 768))
        return jsonify(analyse(backend, img, second))

    return app


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true", help="utiliser effnet_b0_best.pt au lieu de dima806")
    ap.add_argument("--port", type=int, default=5050)
    ap.add_argument("--seul", action="store_true", help="dima806 seul, sans le second détecteur")
    a = ap.parse_args()
    backend = LocalEffNet() if a.local else HFViT()
    second = None if (a.local or a.seul) else SecondDetector()
    print("modèle :", backend.name, "+ CommunityForensics" if second else "", "| classes :", backend.classes)
    make_app(backend, second).run(host="127.0.0.1", port=a.port)
