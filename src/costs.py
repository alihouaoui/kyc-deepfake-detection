"""
Étape 3 du pipeline : coût de l'inaction et des options, sur le même horizon.

Options :
  A. Ne rien faire        : les deepfakes qui passent le KYC actuel deviennent des comptes frauduleux.
  B. Recommandation       : notre détecteur ajouté au KYC ; les dossiers signalés partent en revue manuelle.
                            Chiffrée avec notre modèle ET avec sa référence (baseline FFT, détecteur public tel quel).
  C. Alternative          : acheter une brique anti-deepfake à un fournisseur (prix par contrôle).

Entrées : params.json (hypothèses sourcées), results/roc.json (performances mesurées).
Sorties : results/costs.csv, results/sensitivity.csv, results/summary.json
Usage   : python3 src/costs.py [--protocole inconnu|connu]
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"


def load_params(which="central"):
    raw = json.load(open(ROOT / "params.json"))
    return {k: v[which] for k, v in raw.items() if isinstance(v, dict)}


def tpr_at_fpr(roc, fpr):
    return float(np.interp(fpr, roc["fpr"], roc["tpr"]))


def volumes(p):
    deepfakes = p["inscriptions_par_an"] * p["taux_tentative_fraude"] * p["part_deepfake_dans_fraude"]
    passent = deepfakes * p["part_deepfakes_qui_passent_kyc_actuel"]
    legit = p["inscriptions_par_an"] * (1 - p["taux_tentative_fraude"])
    return deepfakes, passent, legit


def option_inaction(p):
    _, passent, _ = volumes(p)
    per_year = passent * p["perte_par_compte_frauduleux"]
    return dict(ponctuel=0.0, recurrent=0.0, revues=0.0, friction=0.0, pertes=per_year,
                detectes_an=0.0, revues_an=0.0)


def _with_detector(p, tpr, fpr, run_cost, oneoff, price_per_check=0.0):
    _, passent, legit = volumes(p)
    caught = passent * tpr
    n_rev = legit * fpr + caught
    return dict(
        ponctuel=oneoff,
        recurrent=run_cost + price_per_check * p["inscriptions_par_an"],
        revues=n_rev * p["cout_revue_manuelle"],
        friction=legit * fpr * p["abandon_client_legitime_signale"] * p["valeur_client"],
        pertes=(passent - caught) * p["perte_par_compte_frauduleux"],
        detectes_an=caught, revues_an=n_rev)


def option_detecteur(p, roc):
    tpr = tpr_at_fpr(roc, p["taux_faux_positifs_vise"])
    return _with_detector(p, tpr, p["taux_faux_positifs_vise"],
                          p["detecteur_cout_recurrent"] + p["conformite_recurrent"],
                          p["detecteur_cout_ponctuel"] + p["conformite_ponctuel"]), tpr


def option_fournisseur(p):
    return _with_detector(p, p["fournisseur_taux_detection"], p["fournisseur_taux_faux_positifs"],
                          p["conformite_recurrent"], p["conformite_ponctuel"] / 2,
                          price_per_check=p["fournisseur_prix_par_controle"])


def total(o, years):
    return o["ponctuel"] + years * (o["recurrent"] + o["revues"] + o["friction"] + o["pertes"])


def all_options(p, roc, proto):
    years = p["horizon_ans"]
    out = []
    base = option_inaction(p)
    out.append(dict(option="A. Ne rien faire", variante="-", tpr=0.0, **base))
    for model, label in (("notre_modele", "notre modèle v1 (pré-enregistré)"),
                         ("notre_modele_v2", "notre modèle v2 (combinaison)"),
                         ("max_publics", "2 détecteurs publics combinés"),
                         ("dima806", "détecteur public tel quel"),
                         ("fft_baseline", "référence sans deep learning (FFT)")):
        o, tpr = option_detecteur(p, roc[f"{proto}|{model}"])
        out.append(dict(option="B. Détecteur + revue", variante=label, tpr=tpr, **o))
    out.append(dict(option="C. Fournisseur externe", variante="hypothèse fournisseur",
                    tpr=p["fournisseur_taux_detection"], **option_fournisseur(p)))
    df = pd.DataFrame(out)
    df["total_horizon"] = [total(r, years) for r in out]
    df["gain_vs_inaction"] = total(base, years) - df["total_horizon"]
    return df


def sensitivity(roc, proto, reco):
    """Gain net de B (variante recommandée) vs A quand chaque hypothèse passe à son bas / haut."""
    c = load_params("central")
    lo, hi = load_params("bas"), load_params("haut")

    def gain(p):
        o, _ = option_detecteur(p, roc[f"{proto}|{reco}"])
        return total(option_inaction(p), p["horizon_ans"]) - total(o, p["horizon_ans"])

    ref = gain(c)
    rows = []
    for k in c:
        rows.append(dict(hypothese=k, valeur_bas=lo[k], gain_bas=gain({**c, k: lo[k]}),
                         valeur_haut=hi[k], gain_haut=gain({**c, k: hi[k]})))
    df = pd.DataFrame(rows)
    df["amplitude"] = (df.gain_haut - df.gain_bas).abs()
    return ref, df.sort_values("amplitude", ascending=False)


def break_even_loss(roc, proto, reco):
    c = load_params("central")
    for loss in np.arange(50, 20001, 25):
        p = {**c, "perte_par_compte_frauduleux": float(loss)}
        o, _ = option_detecteur(p, roc[f"{proto}|{reco}"])
        if total(option_inaction(p), p["horizon_ans"]) - total(o, p["horizon_ans"]) > 0:
            return float(loss)
    return None


def monte_carlo(roc, proto, reco, n=5000, seed=0):
    """Toutes les hypothèses tirées en même temps (lois triangulaires bas / central / haut),
    et le taux de détection tiré dans son intervalle de confiance bootstrap (results/metrics.csv)."""
    rng = np.random.default_rng(seed)
    raw = {k: v for k, v in json.load(open(ROOT / "params.json")).items() if isinstance(v, dict)}
    m = pd.read_csv(RES / "metrics.csv", dtype={"set": str})
    r = m[(m.protocole == proto) & (m.modele == reco) & (m.set == "tous")].iloc[0]
    fpr = load_params()["taux_faux_positifs_vise"]
    roc_r = roc[f"{proto}|{reco}"]
    tpr_c = tpr_at_fpr(roc_r, fpr)
    lo, hi = (r.tpr01_lo, r.tpr01_hi) if abs(fpr - 0.001) < 1e-9 else (tpr_c * 0.8, min(1, tpr_c * 1.2))
    lo, hi = min(lo, tpr_c), max(hi, tpr_c)
    gains = []
    for _ in range(n):
        p = {k: rng.triangular(v["bas"], v["central"], v["haut"]) if v["bas"] < v["haut"] else v["central"]
             for k, v in raw.items()}
        p["horizon_ans"] = 3
        p["taux_faux_positifs_vise"] = fpr
        tpr = rng.triangular(lo, tpr_c, hi) if lo < hi else tpr_c
        o = _with_detector(p, tpr, fpr, p["detecteur_cout_recurrent"] + p["conformite_recurrent"],
                           p["detecteur_cout_ponctuel"] + p["conformite_ponctuel"])
        gains.append(total(option_inaction(p), 3) - total(o, 3))
    g = np.array(gains)
    return dict(p_gain_positif=float((g > 0).mean()), p5=float(np.percentile(g, 5)),
                mediane=float(np.median(g)), p95=float(np.percentile(g, 95)), tpr_bornes=[float(lo), float(hi)])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--protocole", default="inconnu", choices=["inconnu", "connu"])
    ap.add_argument("--reco", default="max_publics", help="variante recommandée pour la sensibilité")
    a = ap.parse_args()
    roc = json.load(open(RES / "roc.json"))
    p = load_params()
    df = all_options(p, roc, a.protocole)
    df.to_csv(RES / "costs.csv", index=False, float_format="%.0f")
    ref, sens = sensitivity(roc, a.protocole, a.reco)
    sens.to_csv(RES / "sensitivity.csv", index=False, float_format="%.3f")
    be = break_even_loss(roc, a.protocole, a.reco)
    d, passent, legit = volumes(p)
    mc = monte_carlo(roc, a.protocole, a.reco)
    summary = dict(protocole=a.protocole, reco=a.reco, monte_carlo=mc, horizon_ans=p["horizon_ans"], deepfakes_par_an=d,
                   deepfakes_qui_passent_par_an=passent, gain_central_B=ref, perte_seuil_rentabilite=be,
                   options=df.to_dict(orient="records"))
    json.dump(summary, open(RES / "summary.json", "w"), indent=1, ensure_ascii=False, default=float)
    pd.set_option("display.width", 220)
    print(f"Protocole '{a.protocole}' | {d:.0f} tentatives deepfake/an, dont {passent:.0f} passent le KYC actuel")
    print(df[["option", "variante", "tpr", "revues_an", "ponctuel", "recurrent", "revues", "friction", "pertes",
              "total_horizon", "gain_vs_inaction"]].round(0).to_string(index=False))
    print(f"\nGain net central de B ({a.reco}) sur {p['horizon_ans']} ans : {ref:,.0f} EUR")
    print(f"Perte par compte frauduleux à partir de laquelle B devient rentable : {be} EUR")
    print(f"Monte-Carlo (5 000 tirages, horizon 3 ans) : P(gain > 0) = {mc['p_gain_positif']:.0%}, "
          f"gain médian {mc['mediane']:,.0f} EUR, intervalle 90 % [{mc['p5']:,.0f} ; {mc['p95']:,.0f}] EUR")
    print("\nSensibilité (gain net de B si l'hypothèse passe à bas / haut) :")
    print(sens.head(8).round(0).to_string(index=False))
