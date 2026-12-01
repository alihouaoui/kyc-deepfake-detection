"""
Teste des détecteurs déjà entraînés (Hugging Face) sur un échantillon du test, sans aucun ré-entraînement.

Usage :
    python3 bench_pretrained.py --data "dataset/Data Set 1/Data Set 1" --n 250
"""
import argparse
import random
import re
import time
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from sklearn.metrics import balanced_accuracy_score, confusion_matrix, roc_auc_score
from transformers import pipeline

MODELS = [
    "prithivMLmods/Deep-Fake-Detector-v2-Model",
    "dima806/deepfake_vs_real_image_detection",
    "buildborderless/CommunityForensics-DeepfakeDet-ViT",
]
FAKE_PAT = re.compile(r"fake|deepfake|artificial|synthetic|generated|\bai\b|^1$|label_1", re.I)


def sample(root, n, seed=0):
    rng = random.Random(seed)
    out = []
    for cls, y in (("real", 0), ("fake", 1)):
        files = sorted((Path(root) / "test" / cls).glob("*.jpg"))
        out += [(f, y) for f in rng.sample(files, min(n, len(files)))]
    return out


def p_fake(result):
    """result = liste [{label, score}] sur toutes les classes -> proba 'faux'."""
    fake = [r["score"] for r in result if FAKE_PAT.search(r["label"])]
    return sum(fake)


def run(model_id, items, bs=16):
    clf = pipeline("image-classification", model=model_id, device="cpu")
    labels = clf.model.config.id2label
    fake_labels = [l for l in labels.values() if FAKE_PAT.search(l)]
    if len(labels) == 1:  # sortie unique sigmoïde = proba 'faux' (ex. CommunityForensics)
        fake_labels = list(labels.values())
        FAKE_PAT_LOCAL = re.compile(re.escape(fake_labels[0]))
    else:
        FAKE_PAT_LOCAL = FAKE_PAT
    print(f"\n=== {model_id}\n    classes : {labels}  -> comptées comme 'faux' : {fake_labels}")
    if not fake_labels:
        print("    ⚠ aucune classe reconnue comme 'faux', modèle ignoré")
        return None
    t = time.time()
    imgs = [Image.open(f).convert("RGB") for f, _ in items]
    res = clf(imgs, top_k=None, batch_size=bs)
    dt = (time.time() - t) / len(items)
    y = np.array([lab for _, lab in items])
    p = np.array([sum(r["score"] for r in rr if FAKE_PAT_LOCAL.search(r["label"])) for rr in res])
    auc = roc_auc_score(y, p)
    bacc = balanced_accuracy_score(y, p > 0.5)
    cm = confusion_matrix(y, p > 0.5)
    print(f"    AUC={auc:.3f}  balanced acc={bacc:.3f}  ({dt*1000:.0f} ms/image)")
    print(f"    matrice [vrais réels, réels pris pour faux] [faux ratés, faux détectés] :\n    {cm.tolist()}")
    return model_id, auc, bacc, dt


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--n", type=int, default=250, help="images par classe")
    ap.add_argument("--models", nargs="*", default=MODELS)
    a = ap.parse_args()
    torch.set_num_threads(max(1, torch.get_num_threads()))
    items = sample(a.data, a.n)
    print(f"{len(items)} images de test ({a.n} réelles + {a.n} fausses), aucune vue pendant l'entraînement de ces modèles")
    rows = [r for m in a.models if (r := run(m, items))]
    print("\n=== Récapitulatif (hasard = AUC 0.5 / balanced acc 0.5)")
    for m, auc, bacc, dt in sorted(rows, key=lambda r: -r[1]):
        print(f"  {auc:.3f}  {bacc:.3f}  {dt*1000:5.0f} ms  {m}")
