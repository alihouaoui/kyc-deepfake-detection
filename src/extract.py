"""
Étape 1 du pipeline : extraire, pour un échantillon fixe (graine 0) de chaque sous-dataset,
  - le score 'faux' du détecteur public dima806 + son embedding (token CLS, 768 dim)
  - le score 'faux' du détecteur public CommunityForensics
  - le profil spectral FFT (baseline sans deep learning)
Résultat : results/features_set{i}_{split}.npz  (rien n'est ré-entraîné ici)

Usage : python3 src/extract.py --data dataset --n-train 1000 --n-test 500
"""
import argparse
import random
import time
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from transformers import AutoImageProcessor, AutoModelForImageClassification

ROOT = Path(__file__).resolve().parents[1]
DIMA = "dima806/deepfake_vs_real_image_detection"
CF = "buildborderless/CommunityForensics-DeepfakeDet-ViT"


def fft_profile(img, size=128):
    g = np.asarray(img.convert("L").resize((size, size)), dtype=np.float32)
    mag = np.log1p(np.abs(np.fft.fftshift(np.fft.fft2(g))))
    y, x = np.indices(mag.shape)
    r = np.hypot(x - size / 2, y - size / 2).astype(int)
    prof = np.bincount(r.ravel(), mag.ravel()) / np.maximum(np.bincount(r.ravel()), 1)
    return prof[: size // 2]


def sample(d, n, seed):
    rng = random.Random(seed)
    items = []
    for cls, y in (("real", 0), ("fake", 1)):
        files = sorted((d / cls).glob("*.jpg"))
        items += [(f, y) for f in rng.sample(files, min(n, len(files)))]
    return items


@torch.no_grad()
def run(items, dima, dproc, cf, cproc, bs=32):
    emb, p_dima, p_cf, fft = [], [], [], []
    fake_idx = [i for i, l in dima.config.id2label.items() if "fake" in l.lower()][0]
    for k in range(0, len(items), bs):
        imgs = [Image.open(f).convert("RGB") for f, _ in items[k:k + bs]]
        x = dproc(images=imgs, return_tensors="pt")["pixel_values"]
        h = dima.vit(pixel_values=x).last_hidden_state[:, 0]
        p_dima.append(torch.softmax(dima.classifier(h), 1)[:, fake_idx])
        emb.append(h)
        xc = cproc(images=imgs, return_tensors="pt")["pixel_values"]
        p_cf.append(torch.sigmoid(cf(pixel_values=xc).logits[:, 0]))
        fft += [fft_profile(im) for im in imgs]
    return (torch.cat(emb).numpy(), torch.cat(p_dima).numpy(), torch.cat(p_cf).numpy(), np.array(fft))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ROOT / "dataset"))
    ap.add_argument("--n-train", type=int, default=1000, help="images par classe et par set")
    ap.add_argument("--n-test", type=int, default=500)
    a = ap.parse_args()
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    dima, dproc = AutoModelForImageClassification.from_pretrained(DIMA).eval(), AutoImageProcessor.from_pretrained(DIMA)
    cf, cproc = AutoModelForImageClassification.from_pretrained(CF).eval(), AutoImageProcessor.from_pretrained(CF)
    for i in range(1, 5):
        base = Path(a.data) / f"Data Set {i}" / f"Data Set {i}"
        for split, n in (("test", a.n_test), ("train", a.n_train)):
            f = out / f"features_set{i}_{split}.npz"
            if f.exists():
                print("déjà fait :", f.name)
                continue
            items = sample(base / split, n, seed=0)
            t = time.time()
            emb, pd, pc, fft = run(items, dima, dproc, cf, cproc)
            np.savez_compressed(f, emb=emb, p_dima=pd, p_cf=pc, fft=fft,
                                y=np.array([y for _, y in items]),
                                files=np.array([str(p.relative_to(base)) for p, _ in items]))
            print(f"set {i} {split}: {len(items)} images en {time.time() - t:.0f}s -> {f.name}", flush=True)
