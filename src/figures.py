"""
Étape 4 : figures des rapports et des supports (PNG, fond clair).
Entrées : results/metrics.csv, results/costs.csv, results/sensitivity.csv
Sortie  : rapports/figures/*.png
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RES, OUT = ROOT / "results", ROOT / "rapports" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

# palette catégorielle validée (ordre fixe), encres de texte
S = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300"]
INK, INK2, GRID, SURF = "#0b0b0b", "#52514e", "#e6e5e1", "#fcfcfb"
plt.rcParams.update({"axes.formatter.use_locale": False, "font.family": "DejaVu Sans", "font.size": 11, "axes.edgecolor": GRID,
                     "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "figure.facecolor": SURF, "axes.facecolor": SURF, "savefig.dpi": 200})
MODELS = [("notre_modele", "Notre modèle v1"), ("notre_modele_v2", "Notre modèle v2"),
          ("dima806", "dima806 (public)"), ("communityforensics", "CommunityForensics (public)"),
          ("max_publics", "2 publics combinés"), ("fft_baseline", "Baseline Fourier")]


def fig_par_set(m, metric, proto, fname, ylabel, ref=None):
    fig, ax = plt.subplots(figsize=(10, 4.4))
    sets = [1, 2, 3, 4]
    w = 0.13
    for k, (key, lab) in enumerate(MODELS):
        vals = [m[(m.protocole == proto) & (m.modele == key) & (m.set == str(s))][metric].iloc[0] for s in sets]
        x = np.arange(4) + (k - 2.5) * w
        ax.bar(x, vals, w * 0.9, color=S[k], label=lab, zorder=3)
        if key == "notre_modele":
            for xi, v in zip(x, vals):
                ax.text(xi, v + 0.015, f"{v:.2f}".replace(".", ","), ha="center", va="bottom", fontsize=8.5, color=INK)
    if ref is not None:
        ax.axhline(ref[0], color=INK2, lw=1, ls="--", zorder=2)
        ax.text(3.55, ref[0] + 0.01, ref[1], ha="right", va="bottom", fontsize=9, color=INK2)
    ax.set_xticks(range(4), [f"Set {s}" for s in sets])
    ax.set_ylim(0, 1.08)
    ax.set_ylabel(ylabel)
    ax.yaxis.grid(True, color=GRID, zorder=0)
    ax.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.1), fontsize=9.5)
    fig.tight_layout()
    fig.savefig(OUT / fname)
    plt.close(fig)


def fig_couts(c):
    rows = c.copy()
    rows["nom"] = rows.option + np.where(rows.variante != "-", "\n" + rows.variante, "")
    years = None
    comps = [("pertes", "Pertes de fraude", "#e34948"), ("revues", "Revues manuelles", S[0]),
             ("friction", "Clients perdus", S[3]), ("outil", "Outil + conformité", "#6250d6")]
    # coûts sur l'horizon : ponctuel + horizon x récurrent
    tot = rows.total_horizon
    h = (tot - rows.ponctuel) / (rows.recurrent + rows.revues + rows.friction + rows.pertes).replace(0, np.nan)
    h = h.fillna(h.dropna().iloc[0])
    vals = {"pertes": rows.pertes * h, "revues": rows.revues * h, "friction": rows.friction * h,
            "outil": rows.ponctuel + rows.recurrent * h}
    fig, ax = plt.subplots(figsize=(9, 4.4))
    y = np.arange(len(rows))[::-1]
    left = np.zeros(len(rows))
    for key, lab, col in comps:
        v = vals[key].values / 1e6
        ax.barh(y, v, left=left, color=col, label=lab, height=0.6, edgecolor=SURF, linewidth=1.5, zorder=3)
        left += v
    for yi, t in zip(y, tot.values / 1e6):
        ax.text(t + left.max() * 0.01, yi, f"{t:.2f} M€".replace(".", ","), va="center", fontsize=9.5, color=INK)
    ax.set_yticks(y, rows.nom, fontsize=9)
    ax.set_xlabel(f"Coût total sur l'horizon (M€)")
    ax.xaxis.grid(True, color=GRID, zorder=0)
    ax.set_xlim(0, left.max() * 1.18)
    ax.legend(frameon=False, ncol=4, loc="upper center", bbox_to_anchor=(0.45, -0.13), fontsize=9)
    fig.tight_layout()
    fig.savefig(OUT / "couts_options.png")
    plt.close(fig)


NOMS = {"perte_par_compte_frauduleux": "Perte par compte frauduleux",
        "part_deepfakes_qui_passent_kyc_actuel": "Part des faux qui passent le contrôle actuel",
        "part_deepfake_dans_fraude": "Part de faux visages dans la fraude",
        "taux_tentative_fraude": "Taux de tentatives de fraude",
        "inscriptions_par_an": "Inscriptions par an", "taux_faux_positifs_vise": "Clients honnêtes envoyés en revue",
        "cout_revue_manuelle": "Coût d'une revue manuelle", "horizon_ans": "Horizon",
        "abandon_client_legitime_signale": "Abandon des clients vérifiés", "valeur_client": "Valeur d'un client",
        "detecteur_cout_ponctuel": "Coût de construction", "detecteur_cout_recurrent": "Coût d'exploitation",
        "conformite_ponctuel": "Conformité (ponctuel)", "conformite_recurrent": "Conformité (annuel)"}


def fig_sensibilite(s, ref):
    s = s[s.hypothese.isin(NOMS)].head(8).iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 4.4))
    y = np.arange(len(s))
    lo, hi = s.gain_bas.values / 1e6, s.gain_haut.values / 1e6
    r = ref / 1e6
    ax.barh(y, lo - r, left=r, color=S[1], height=0.55, label="valeur basse de l'hypothèse", zorder=3)
    ax.barh(y, hi - r, left=r, color=S[0], height=0.55, label="valeur haute de l'hypothèse", zorder=3)
    ax.axvline(0, color=INK, lw=1.2, zorder=4)
    ax.axvline(r, color=INK2, lw=1, ls="--", zorder=4)
    ax.text(r, len(s) - 0.35, f" scénario central : {r:+.2f} M€".replace(".", ","), fontsize=9, color=INK2)
    ax.set_yticks(y, [NOMS[h] for h in s.hypothese], fontsize=9.5)
    ax.set_xlabel("Gain net vs ne rien faire, sur l'horizon (M€) — à droite de 0 : rentable")
    ax.xaxis.grid(True, color=GRID, zorder=0)
    ax.legend(frameon=False, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.14), fontsize=9)
    fig.tight_layout()
    fig.savefig(OUT / "sensibilite.png")
    plt.close(fig)


def fig_public(c):
    """Version grand public : trois choix, un seul chiffre chacun."""
    pick = [("A. Ne rien faire", "-", "Ne rien faire", "#e34948"),
            ("B. Détecteur + revue", "2 détecteurs publics combinés", "Contrôle automatique\n+ vérification humaine", S[0]),
            ("C. Fournisseur externe", "hypothèse fournisseur", "Acheter un service\nspécialisé", "#8c8c94")]
    fig, ax = plt.subplots(figsize=(9, 3.6))
    for k, (o, v, lab, col) in enumerate(pick):
        t = c[(c.option == o) & (c.variante == v)].total_horizon.iloc[0] / 1e6
        ax.barh(2 - k, t, color=col, height=0.55, zorder=3)
        ax.text(t + 0.05, 2 - k, f"{t:.1f} M€".replace(".", ","), va="center", fontsize=16, fontweight="bold", color=INK)
    ax.set_yticks([2, 1, 0], [p[2] for p in pick], fontsize=13)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.set_xlim(0, 4.2)
    ax.set_title("Ce que coûte chaque choix sur 3 ans (pertes + vérifications + clients perdus + outil)",
                 fontsize=11, color=INK2, loc="left")
    fig.tight_layout()
    fig.savefig(OUT / "public_options.png")
    plt.close(fig)


if __name__ == "__main__":
    m = pd.read_csv(RES / "metrics.csv", dtype={"set": str})
    fig_par_set(m, "auc", "inconnu", "auc_inconnu.png", "AUC (0,5 = hasard)", ref=(0.5, "hasard"))
    fig_par_set(m, "auc", "connu", "auc_connu.png", "AUC (0,5 = hasard)", ref=(0.5, "hasard"))
    fig_par_set(m, "tpr_fpr1", "inconnu", "detection_fpr1_inconnu.png",
                "Part des faux arrêtés\n(1 % d'honnêtes en revue)", ref=(0.5, "seuil de l'hypothèse : 50 %"))
    fig_couts(pd.read_csv(RES / "costs.csv"))
    fig_public(pd.read_csv(RES / "costs.csv"))
    import json
    summ = json.load(open(RES / "summary.json"))
    fig_sensibilite(pd.read_csv(RES / "sensitivity.csv"), summ["gain_central_B"])
    print("figures :", sorted(p.name for p in OUT.glob("*.png")))
