"""
Détection visages réels vs faux — Kaggle "Real & Fake Images Dataset for image forensics".

Structure attendue (après dézip) :
    DATA/train/{real,fake}/  DATA/validation/{real,fake}/  DATA/test/{real,fake}/
(les noms exacts des sous-dossiers sont lus automatiquement par ImageFolder)

Étapes :
    1. audit     : comptes par classe, formats, tailles (détecte les raccourcis type PNG vs JPEG)
    2. baseline  : classe majoritaire + régression logistique sur spectre FFT
    3. cnn       : EfficientNet-B0 pré-entraîné ImageNet, fine-tuning (modèle principal)

Usage :
    python3 train.py --data /chemin/vers/dataset --step audit
    python3 train.py --data /chemin/vers/dataset --step baseline
    python3 train.py --data /chemin/vers/dataset --step cnn --epochs 5
"""
import argparse
import collections
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (balanced_accuracy_score, classification_report,
                             confusion_matrix, roc_auc_score)
from torch import nn
from torch.utils.data import DataLoader
from torchvision import datasets, models, transforms

DEVICE = "mps" if torch.backends.mps.is_available() else ("cuda" if torch.cuda.is_available() else "cpu")
EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def split_dir(root, name):
    root = Path(root).expanduser()
    if not root.is_dir():
        raise SystemExit(
            f"Dossier '{root}' introuvable (cherché depuis {Path.cwd()}).\n"
            "Télécharge le dataset Kaggle, dézippe-le, puis passe son chemin à --data.")
    wanted = {name.lower()} | ({"val", "valid"} if name == "validation" else set())
    # le zip Kaggle peut ajouter un ou deux niveaux de dossier : on cherche jusqu'à 3 niveaux
    for depth in range(4):
        for p in sorted(root.glob("/".join(["*"] * (depth + 1)))):
            if p.is_dir() and p.name.lower() in wanted:
                return p
    found = sorted(str(p.relative_to(root)) for p in root.glob("*/*") if p.is_dir())[:15]
    raise SystemExit(f"Pas de dossier '{name}' dans {root}. Sous-dossiers vus : {found}")


# ---------------------------------------------------------------- 1. audit
def audit(root):
    for split in ("train", "validation", "test"):
        d = split_dir(root, split)
        print(f"\n== {split}")
        for cls in sorted(p for p in d.iterdir() if p.is_dir()):
            files = [f for f in cls.rglob("*") if f.suffix.lower() in EXT]
            exts = collections.Counter(f.suffix.lower() for f in files)
            sizes = collections.Counter(Image.open(f).size for f in files[:300])
            print(f"  {cls.name:10s} n={len(files):6d}  ext={dict(exts)}  tailles(300 1ères)={sizes.most_common(3)}")
    print("\n⚠ Si real et fake n'ont pas le même format/taille, le modèle peut apprendre ce raccourci "
          "au lieu des artefacts de génération → tout ré-encoder pareil (fait dans le pipeline : resize + RGB).")


# ---------------------------------------------------------------- 2. baseline
def fft_feature(path, size=128):
    img = Image.open(path).convert("L").resize((size, size))
    f = np.fft.fftshift(np.fft.fft2(np.asarray(img, dtype=np.float32)))
    mag = np.log1p(np.abs(f))
    # profil radial moyen : les GAN laissent des pics en hautes fréquences
    y, x = np.indices(mag.shape)
    r = np.hypot(x - size / 2, y - size / 2).astype(int)
    prof = np.bincount(r.ravel(), mag.ravel()) / np.maximum(np.bincount(r.ravel()), 1)
    return prof[: size // 2]


def load_fft(d, limit=3000):
    X, y = [], []
    classes = sorted(p.name for p in d.iterdir() if p.is_dir())
    for i, c in enumerate(classes):
        files = [f for f in (d / c).rglob("*") if f.suffix.lower() in EXT][:limit]
        X += [fft_feature(f) for f in files]
        y += [i] * len(files)
    return np.array(X), np.array(y), classes


def baseline(root):
    Xtr, ytr, classes = load_fft(split_dir(root, "train"))
    Xte, yte, _ = load_fft(split_dir(root, "test"))
    maj = np.bincount(ytr).argmax()
    print(f"Classe majoritaire ({classes[maj]}) : accuracy test = {(yte == maj).mean():.3f}")
    clf = LogisticRegression(max_iter=2000).fit(Xtr, ytr)
    p = clf.predict_proba(Xte)[:, 1]
    print(f"LogReg spectre FFT : AUC={roc_auc_score(yte, p):.3f}  "
          f"balanced acc={balanced_accuracy_score(yte, p > .5):.3f}")


# ---------------------------------------------------------------- 3. CNN
def loaders(root, bs=32, workers=0):
    norm = transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
    tr = transforms.Compose([
        transforms.Resize((224, 224)), transforms.RandomHorizontalFlip(),
        transforms.ColorJitter(0.1, 0.1, 0.1), transforms.ToTensor(), norm])
    ev = transforms.Compose([transforms.Resize((224, 224)), transforms.ToTensor(), norm])
    sets = {s: datasets.ImageFolder(split_dir(root, s), tr if s == "train" else ev)
            for s in ("train", "validation", "test")}
    print("classes :", sets["train"].class_to_idx)
    import json
    json.dump(sets["train"].classes, open("classes.json", "w"))  # lu par app.py
    return {s: DataLoader(ds, bs, shuffle=(s == "train"), num_workers=workers) for s, ds in sets.items()}, sets


@torch.no_grad()
def evaluate(model, dl):
    model.eval()
    ps, ys = [], []
    for x, y in dl:
        ps.append(torch.softmax(model(x.to(DEVICE)), 1)[:, 1].cpu())
        ys.append(y)
    return torch.cat(ys).numpy(), torch.cat(ps).numpy()


def cnn(root, epochs, workers=0):
    dls, sets = loaders(root, workers=workers)
    print("device :", DEVICE)
    model = models.efficientnet_b0(weights=models.EfficientNet_B0_Weights.IMAGENET1K_V1)
    model.classifier[1] = nn.Linear(model.classifier[1].in_features, 2)
    model.to(DEVICE)
    opt = torch.optim.AdamW(model.parameters(), lr=3e-4, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    lossf = nn.CrossEntropyLoss()
    best = 0
    for ep in range(epochs):
        model.train()
        for i, (x, y) in enumerate(dls["train"]):
            opt.zero_grad()
            loss = lossf(model(x.to(DEVICE)), y.to(DEVICE))
            loss.backward()
            opt.step()
            if i % 100 == 0:
                print(f"ep{ep} it{i} loss={loss.item():.4f}")
        sched.step()
        y, p = evaluate(model, dls["validation"])
        auc = roc_auc_score(y, p)
        print(f"epoch {ep}: val AUC={auc:.4f} balanced acc={balanced_accuracy_score(y, p > .5):.4f}")
        if auc > best:
            best = auc
            torch.save(model.state_dict(), "effnet_b0_best.pt")
    model.load_state_dict(torch.load("effnet_b0_best.pt"))
    y, p = evaluate(model, dls["test"])
    names = list(sets["test"].class_to_idx)
    print(f"\nTEST  AUC={roc_auc_score(y, p):.4f}  balanced acc={balanced_accuracy_score(y, p > .5):.4f}")
    print(confusion_matrix(y, p > .5))
    print(classification_report(y, p > .5, target_names=names, digits=3))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--step", choices=["audit", "baseline", "cnn"], default="audit")
    ap.add_argument("--epochs", type=int, default=5)
    ap.add_argument("--device", choices=["auto", "cpu", "mps", "cuda"], default="auto")
    ap.add_argument("--workers", type=int, default=0, help=">0 peut bloquer sur macOS")
    a = ap.parse_args()
    if a.device != "auto":
        DEVICE = a.device
    {"audit": lambda: audit(a.data), "baseline": lambda: baseline(a.data),
     "cnn": lambda: cnn(a.data, a.epochs, a.workers)}[a.step]()
