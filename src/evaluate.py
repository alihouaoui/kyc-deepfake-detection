"""
Étape 2 du pipeline : comparer les détecteurs sur des images jamais vues.

Modèles comparés (tous sur les mêmes images de test) :
  - regle_actuelle  : aucune détection (la situation d'aujourd'hui) -> référence
  - fft_baseline    : régression logistique sur le spectre de Fourier (pas de deep learning)
  - dima806         : détecteur public, utilisé tel quel
  - communityforensics : détecteur public, utilisé tel quel
  - notre_modele    : régression logistique sur les embeddings dima806, entraînée sur nos 4 sets
Deux protocoles :
  - "connu"   : entraîné sur les 4 sets, testé sur les tests des 4 sets
  - "inconnu" : leave-one-set-out = entraîné sur 3 sets, testé sur le 4e (type de faux jamais vu)

Sorties : results/metrics.csv, results/roc.json (lu par le prototype et par src/costs.py)
Usage : python3 src/evaluate.py
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score, roc_auc_score, roc_curve
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
SETS = [1, 2, 3, 4]
rng = np.random.default_rng(0)


def load(i, split):
    return dict(np.load(RES / f"features_set{i}_{split}.npz"))


def clf():
    return make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000, C=0.5))


def tpr_at(y, p, fpr_target):
    fpr, tpr, _ = roc_curve(y, p)
    return float(np.interp(fpr_target, fpr, tpr))


def auc_ci(y, p, n=300):
    s = []
    for _ in range(n):
        idx = rng.integers(0, len(y), len(y))
        if len(set(y[idx])) == 2:
            s.append(roc_auc_score(y[idx], p[idx]))
    return np.percentile(s, [2.5, 97.5])


def tpr_ci(y, p, fpr_target, n=300):
    s = []
    for _ in range(n):
        idx = rng.integers(0, len(y), len(y))
        if len(set(y[idx])) == 2:
            s.append(tpr_at(y[idx], p[idx], fpr_target))
    return np.percentile(s, [2.5, 97.5])


def roc_points(y, p, k=120):
    fpr, tpr, thr = roc_curve(y, p)
    keep = np.unique(np.linspace(0, len(fpr) - 1, k).astype(int))
    return {"fpr": fpr[keep].round(5).tolist(), "tpr": tpr[keep].round(5).tolist()}


def main():
    tr = {i: load(i, "train") for i in SETS}
    te = {i: load(i, "test") for i in SETS}
    scores = {}  # (protocole, modèle) -> {set: proba}

    # détecteurs publics : pas d'entraînement, mêmes scores dans les deux protocoles
    for proto in ("connu", "inconnu"):
        scores[(proto, "dima806")] = {i: te[i]["p_dima"] for i in SETS}
        scores[(proto, "communityforensics")] = {i: te[i]["p_cf"] for i in SETS}
        scores[(proto, "regle_actuelle")] = {i: np.zeros(len(te[i]["y"])) for i in SETS}

    # itération 2 (ajoutée le 01/12/2026 après lecture des résultats par set, voir journal du rapport) :
    #  - combinaison sans apprentissage : on garde le plus méfiant des deux détecteurs publics
    #  - notre modèle v2 : embedding dima806 + scores des deux détecteurs publics
    for proto in ("connu", "inconnu"):
        scores[(proto, "max_publics")] = {i: np.maximum(te[i]["p_dima"], te[i]["p_cf"]) for i in SETS}
    lg = lambda p: np.log(np.clip(p, 1e-6, 1 - 1e-6) / (1 - np.clip(p, 1e-6, 1 - 1e-6)))
    for d in list(tr.values()) + list(te.values()):
        d["combo"] = np.hstack([d["emb"], lg(d["p_dima"])[:, None], lg(d["p_cf"])[:, None]])

    for feat, name in (("fft", "fft_baseline"), ("emb", "notre_modele"), ("combo", "notre_modele_v2")):
        X = np.concatenate([tr[i][feat] for i in SETS])
        Y = np.concatenate([tr[i]["y"] for i in SETS])
        m = clf().fit(X, Y)
        scores[("connu", name)] = {i: m.predict_proba(te[i][feat])[:, 1] for i in SETS}
        out = {}
        for held in SETS:
            others = [i for i in SETS if i != held]
            m = clf().fit(np.concatenate([tr[i][feat] for i in others]),
                          np.concatenate([tr[i]["y"] for i in others]))
            out[held] = m.predict_proba(te[held][feat])[:, 1]
        scores[("inconnu", name)] = out

    rows, roc = [], {}
    for (proto, name), per_set in scores.items():
        for i in SETS + ["tous"]:
            y = np.concatenate([te[s]["y"] for s in SETS]) if i == "tous" else te[i]["y"]
            p = np.concatenate([per_set[s] for s in SETS]) if i == "tous" else per_set[i]
            if name == "regle_actuelle":
                rows.append(dict(protocole=proto, modele=name, set=i, auc=0.5, auc_lo=0.5, auc_hi=0.5,
                                 bal_acc=0.5, tpr_fpr01=0.0, tpr01_lo=0.0, tpr01_hi=0.0,
                                 tpr_fpr1=0.0, tpr_fpr5=0.0, n=len(y)))
                continue
            lo, hi = auc_ci(y, p)
            rows.append(dict(protocole=proto, modele=name, set=i, auc=roc_auc_score(y, p), auc_lo=lo, auc_hi=hi,
                             bal_acc=balanced_accuracy_score(y, p > 0.5),
                             tpr_fpr01=tpr_at(y, p, 0.001),
                             **dict(zip(("tpr01_lo", "tpr01_hi"), tpr_ci(y, p, 0.001) if i == "tous" else (np.nan, np.nan))),
                             tpr_fpr1=tpr_at(y, p, 0.01), tpr_fpr5=tpr_at(y, p, 0.05), n=len(y)))
            if i == "tous":
                roc[f"{proto}|{name}"] = roc_points(y, p)
    df = pd.DataFrame(rows)
    df.to_csv(RES / "metrics.csv", index=False, float_format="%.4f")
    json.dump(roc, open(RES / "roc.json", "w"))
    pd.set_option("display.width", 200)
    print(df[df.set == "tous"].round(3).to_string(index=False))
    print("\nAUC par set :")
    print(df.pivot_table(index=["protocole", "modele"], columns="set", values="auc").round(3))


if __name__ == "__main__":
    main()
