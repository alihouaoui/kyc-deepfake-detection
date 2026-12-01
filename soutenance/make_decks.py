"""
Génère les deux supports de soutenance (16:9) à partir des résultats du dépôt.
  soutenance/pitch_technique.pptx     : jury informé (méthode, évaluation, limites)
  soutenance/pitch_grand_public.pptx  : décideur non spécialiste (enjeux, coûts, recommandation)
Usage : .venv/bin/python soutenance/make_decks.py
"""
import json
from pathlib import Path

import pandas as pd
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt, Emu

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "rapports" / "figures"
OUT = ROOT / "soutenance"
S = json.load(open(ROOT / "results" / "summary.json"))
M = pd.read_csv(ROOT / "results" / "metrics.csv", dtype={"set": str})

INK, INK2, MUTED = RGBColor(0x1d, 0x1d, 0x1f), RGBColor(0x52, 0x51, 0x4e), RGBColor(0x8c, 0x8c, 0x94)
ACC, RED, GREEN, BG = RGBColor(0x2a, 0x78, 0xd6), RGBColor(0xc6, 0x2f, 0x2e), RGBColor(0x1f, 0x7a, 0x4d), RGBColor(0xfc, 0xfc, 0xfb)
FONT = "Arial"
W, H = Inches(13.333), Inches(7.5)


def eur(x, unit="M"):
    return (f"{x/1e6:.2f} M€" if unit == "M" else f"{x/1e3:.0f} k€").replace(".", ",")


def opt(variante):
    return next(o for o in S["options"] if o["variante"] == variante)


A = next(o for o in S["options"] if o["option"].startswith("A."))
B1 = opt("2 détecteurs publics combinés")
B3 = opt("notre modèle v1 (pré-enregistré)")
B2 = opt("détecteur public tel quel")
C = opt("hypothèse fournisseur")
MC = S["monte_carlo"]


def metric(model, proto, col, s="tous"):
    return M[(M.modele == model) & (M.protocole == proto) & (M.set == s)][col].iloc[0]


class Deck:
    def __init__(self, tag):
        self.p = Presentation()
        self.p.slide_width, self.p.slide_height = W, H
        self.tag = tag
        self.n = 0

    def _txt(self, slide, x, y, w, h, text, size=18, color=INK, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
        tb = slide.shapes.add_textbox(x, y, w, h)
        tf = tb.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = anchor
        tf.margin_left = tf.margin_right = Inches(0.05)
        lines = text if isinstance(text, list) else [text]
        for i, line in enumerate(lines):
            par = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            par.alignment = align
            run = par.add_run()
            run.text = line
            run.font.size, run.font.name, run.font.bold = Pt(size), FONT, bold
            run.font.color.rgb = color
            par.space_after = Pt(size * 0.45)
        return tb

    def slide(self, kicker, title, notes=""):
        s = self.p.slides.add_slide(self.p.slide_layouts[6])
        s.background.fill.solid()
        s.background.fill.fore_color.rgb = BG
        self.n += 1
        if kicker:
            self._txt(s, Inches(0.6), Inches(0.35), Inches(9), Inches(0.4), f"< {kicker} />", 13, ACC, True)
        if title:
            self._txt(s, Inches(0.6), Inches(0.7), Inches(12.1), Inches(1.1), title, 30, INK, True)
        self._txt(s, Inches(0.6), Inches(7.0), Inches(9), Inches(0.3), self.tag, 10, MUTED)
        self._txt(s, Inches(12.0), Inches(7.0), Inches(0.8), Inches(0.3), str(self.n), 10, MUTED, align=PP_ALIGN.RIGHT)
        if notes:
            s.notes_slide.notes_text_frame.text = notes
        return s

    def bullets(self, s, items, x=0.6, y=1.9, w=12.1, h=4.9, size=20):
        tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = tb.text_frame
        tf.word_wrap = True
        for i, it in enumerate(items):
            sub = it.startswith("  ")
            par = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            r = par.add_run()
            r.text = ("– " if sub else "• ") + it.strip()
            r.font.size, r.font.name = Pt(size - (3 if sub else 0)), FONT
            r.font.color.rgb = INK2 if sub else INK
            par.level = 1 if sub else 0
            par.space_after = Pt(9)
        return tb

    def image(self, s, path, x, y, w=None, h=None):
        return s.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w) if w else None, Inches(h) if h else None)

    def big(self, s, x, y, w, value, label, color=INK, vsize=54):
        hv = vsize / 72 * 1.25 + 0.15
        self._txt(s, Inches(x), Inches(y), Inches(w), Inches(hv), value, vsize, color, True)
        self._txt(s, Inches(x), Inches(y + hv + 0.05), Inches(w), Inches(1.2), label, 16, INK2)

    def table(self, s, rows, x, y, w, col_w, size=15, header_color=INK2):
        shp = s.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(0.45 * len(rows)))
        t = shp.table
        for j, cw in enumerate(col_w):
            t.columns[j].width = Inches(cw)
        for i, row in enumerate(rows):
            for j, val in enumerate(row):
                c = t.cell(i, j)
                c.fill.solid()
                c.fill.fore_color.rgb = RGBColor(0xee, 0xed, 0xe9) if i == 0 else BG
                c.text = ""
                par = c.text_frame.paragraphs[0]
                r = par.add_run()
                bold = i == 0 or (isinstance(val, str) and val.startswith("**"))
                r.text = val.strip("*") if isinstance(val, str) else str(val)
                r.font.size, r.font.name, r.font.bold = Pt(size), FONT, bold
                r.font.color.rgb = header_color if i == 0 else INK
                par.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.RIGHT
                c.margin_top = c.margin_bottom = Inches(0.04)
        return shp

    def save(self, name):
        self.p.save(OUT / name)
        print("écrit :", OUT / name, f"({self.n} diapos)")


def pct(x):
    return f"{x*100:.0f} %"


# ====================================================================== technique
def technique():
    d = Deck("Data to Decision · Faux visages à l'inscription · Pitch technique")
    s = d.slide("", "")
    d._txt(s, Inches(0.6), Inches(2.0), Inches(12), Inches(0.5), "< PITCH TECHNIQUE />", 16, ACC, True)
    d._txt(s, Inches(0.6), Inches(2.6), Inches(12), Inches(2), ["Faux visages à l'inscription bancaire en ligne :",
           "un détecteur vaut-il ce qu'il coûte ?"], 38, INK, True)
    d._txt(s, Inches(0.6), Inches(4.7), Inches(12), Inches(0.5), "Epitech D-DAT-904 · Groupe [noms] · 30/11/2026", 16, INK2)

    s = d.slide("CADRAGE", "Une hypothèse qui peut être contredite",
                "Insister : le seuil et la règle de rejet ont été fixés AVANT de lancer l'expérience.")
    d.bullets(s, ["Décideur : responsable fraude et conformité de l'entrée en relation d'une banque en ligne (fictive, ~840 000 inscriptions / an)",
                  "Situation actuelle : pièce d'identité + selfie via un prestataire, sans contrôle dédié aux visages fabriqués",
                  "Hypothèse : à ≤ 1 % de clients honnêtes envoyés en revue, une détection automatique arrête ≥ 50 % des faux d'un type jamais vu, et son gain net sur 3 ans est > 0",
                  "Rejet : < 50 % de détection sur un type de faux non vu, ou gain net ≤ 0",
                  "Cible : image de visage fabriqué ou manipulé (1) / réel (0)"], size=20)

    s = d.slide("DONNÉES", "Un dataset utile, mais aux origines floues",
                "La licence Apache 2.0 est déclarée par l'auteur, mais les sources amont ne sont pas citées : usage pédagogique uniquement, aucune image versée.")
    d.table(s, [["Kaggle « Real & Fake Images for image forensics »", "Real", "Fake"],
                ["Train (par sous-dataset)", "20 000", "20 000"], ["Validation", "~6 200", "~6 160"],
                ["Test", "~2 600", "~2 620"]], 0.6, 1.9, 6.4, [3.6, 1.4, 1.4], 15)
    d.bullets(s, ["4 sous-datasets = 4 familles de faux (manipulés vs générés)",
                  "JPG 256×256 dans les 2 classes : pas de raccourci par le format",
                  "Générateurs et sources non documentés, au plus tard 2024",
                  "Visages réels = données personnelles : seuls des scores et vecteurs sont conservés",
                  "Biais : 50/50 ici, ~1 faux pour 2 300 honnêtes en réalité"], x=7.3, y=1.9, w=5.6, size=17)

    s = d.slide("MÉTHODE", "Six candidats, deux protocoles, une métrique métier",
                "Notre modèle = réseau public figé + régression logistique : la méthode standard sans GPU.")
    d.table(s, [["Candidat", "Rôle"], ["Règle actuelle (aucune détection)", "référence sans modèle"],
                ["Baseline Fourier (régression sur le spectre)", "référence naïve"],
                ["dima806, CommunityForensics (publics, tels quels)", "« sur étagère »"],
                ["Notre modèle v1 : vecteur interne dima806 + régression logistique", "pré-enregistré"],
                ["v2 et « 2 publics combinés »", "exploratoires (ajoutés après)"]], 0.6, 1.85, 7.6, [5.2, 2.4], 14)
    d.bullets(s, ["Protocole « connu » : entraîné et testé sur les 4 familles",
                  "Protocole « inconnu » : entraîné sur 3, testé sur la 4ᵉ (×4)",
                  "Métrique métier : % de faux arrêtés à 1 % et 0,1 % de faux positifs",
                  "AUC + IC 95 % bootstrap ; 8 000 images d'entraînement, 4 000 de test"], x=8.5, y=1.85, w=4.5, size=16)

    s = d.slide("RÉSULTAT 1", "Chaque détecteur public a un angle mort, et pas le même",
                "Lire les barres du set 2 et du set 4 : dima806 et CommunityForensics sont complémentaires. La baseline Fourier est au hasard.")
    d.image(s, FIG / "auc_inconnu.png", 0.6, 1.8, w=8.3)
    d.bullets(s, [f"Baseline Fourier : AUC {metric('fft_baseline','inconnu','auc'):.2f}".replace(".", ","),
                  "dima806 : 0,55 sur le set 2",
                  "CommunityForensics : 0,54 sur le set 4",
                  f"Notre v1 : {metric('notre_modele','connu','auc'):.2f} si la famille est connue, {metric('notre_modele','inconnu','auc'):.2f} sinon".replace(".", ",")],
              x=9.2, y=2.0, w=3.8, size=16)

    s = d.slide("RÉSULTAT 2", "Hypothèse rejetée pour notre modèle",
                "Le chiffre à retenir : 14 % au lieu de 50 %. 3 % sur le set 2, la famille la plus réaliste.")
    d.image(s, FIG / "detection_fpr1_inconnu.png", 0.6, 1.8, w=8.3)
    d.big(s, 9.3, 2.0, 3.6, pct(metric("notre_modele", "inconnu", "tpr_fpr1")), "des faux arrêtés à 1 % de faux positifs, sur une famille jamais vue (seuil : 50 %)", RED)
    d._txt(s, Inches(9.3), Inches(4.6), Inches(3.6), Inches(1.8),
           "Conséquence : construire un détecteur sur les faux d'aujourd'hui ne protège pas des faux de demain.", 15, INK2)

    s = d.slide("RÉSULTAT EXPLORATOIRE", "Combiner les deux détecteurs publics",
                "Dire les deux réserves avec la même force que le résultat.")
    d.big(s, 0.6, 1.9, 5.5, f"{pct(metric('max_publics','inconnu','tpr_fpr01'))}",
          f"des faux arrêtés avec 0,1 % de clients honnêtes en revue (IC 95 % : {pct(metric('max_publics','inconnu','tpr01_lo'))}–{pct(metric('max_publics','inconnu','tpr01_hi'))})", ACC, 60)
    d.big(s, 0.6, 4.3, 5.5, pct(metric("max_publics", "inconnu", "tpr_fpr1")), "à 1 % de clients honnêtes en revue", ACC, 44)
    d.bullets(s, ["Règle : garder le plus méfiant des deux scores. Aucun entraînement",
                  "Réserve 1 : chaque famille semble déjà connue d'un des deux détecteurs. Ce n'est PAS un test sur un générateur inconnu",
                  "Réserve 2 : à 0,1 %, l'estimation repose sur 2 images honnêtes signalées sur 2 000",
                  "Seuil réglé sur le test : à recalibrer sur le trafic réel"], x=6.6, y=1.9, w=6.3, size=17)

    s = d.slide("DU SCORE AUX EUROS", "Le taux de base décide de tout",
                "8 200 clients honnêtes en revue pour 360 fraudeurs à 1 % : c'est pour ça qu'on règle à 0,1 %.")
    d.image(s, FIG / "couts_options.png", 0.5, 1.75, w=7.9)
    d.bullets(s, [f"~{round(S['deepfakes_par_an'], -2):,.0f} tentatives / an, ~{S['deepfakes_qui_passent_par_an']:.0f} passent le contrôle actuel".replace(",", " "),
                  f"Inaction : {eur(A['total_horizon'])} sur 3 ans",
                  f"2 publics combinés, seuil 0,1 % : {eur(B1['gain_vs_inaction'])} vs inaction",
                  f"Références : dima806 seul {eur(B2['gain_vs_inaction'])}, notre v1 {eur(B3['gain_vs_inaction'])}",
                  f"Fournisseur à 0,80 €/contrôle : {eur(C['gain_vs_inaction'])}"], x=8.6, y=1.9, w=4.4, size=15)

    s = d.slide("INCERTITUDE", "La perte par compte frauduleux domine",
                "Le Monte-Carlo ne couvre pas un générateur inconnu des deux détecteurs : c'est ce que la phase d'observation teste.")
    d.image(s, FIG / "sensibilite.png", 0.5, 1.75, w=7.9)
    d.bullets(s, [f"Seuil de rentabilité : {S['perte_seuil_rentabilite']:.0f} € de perte par compte",
                  f"Monte-Carlo (5 000 tirages, toutes hypothèses + IC de détection) : P(gain > 0) = {MC['p_gain_positif']*100:.0f} %",
                  f"Intervalle à 90 % : {eur(MC['p5'])} à {eur(MC['p95'])}",
                  "Hypothèses non sourcées : part des faux qui passent, perte centrale, abandon"], x=8.6, y=1.9, w=4.4, size=15)

    s = d.slide("LIMITES", "Ce que nos chiffres ne disent pas", "Chaque limite a une parade dans la recommandation.")
    d.table(s, [["Limite", "Ce qui la lèverait"],
                ["Images de visages, pas des selfies réels ; pas d'injection vidéo", "Observation sur le trafic réel"],
                ["Générateurs anciens, non documentés", "Test sur 2 outils récents et datés"],
                ["Données d'entraînement des détecteurs publics inconnues", "Générateur absent des deux"],
                ["2 000 images honnêtes : faux positifs à 0,1 % imprécis", "Mesure sur 100 000+ inscriptions"],
                ["Aucune variable démographique", "Test d'équité représentatif"],
                ["Coûts : 3 hypothèses non sourcées", "Pertes internes réelles"]], 0.6, 1.9, 12.1, [7.4, 4.7], 15)

    s = d.slide("RECOMMANDATION", "Mesurer 3 mois, puis décider sur 4 critères fixés aujourd'hui",
                "Ni déployer, ni ne rien faire : mesurer. Les critères sont fixés avant, pour ne pas les ajuster après coup.")
    d.table(s, [["Critère de passage en production", "Seuil"],
                ["Clients honnêtes signalés sur le trafic réel", "≤ 0,2 %"],
                ["Faux arrêtés sur 2 outils récents jamais vus", "≥ 30 %"],
                ["Écart de signalement entre groupes de clients", "≤ 1,5×"],
                ["Perte moyenne réelle par compte frauduleux", "≥ 650 €"]], 0.6, 1.9, 7.4, [5.6, 1.8], 16)
    d.bullets(s, ["Phase 1 : scores enregistrés, aucun client impacté, ~100 k€",
                  "Phase 2 : seuil 0,1 %, revue humaine, tests trimestriels",
                  "Échec d'un critère → renégocier l'option fournisseur (≤ 0,30 €/contrôle)",
                  "Pas de refus automatique (RGPD art. 22) ; AIPD ; hors haut risque AI Act selon notre lecture"], x=8.3, y=1.9, w=4.7, size=16)

    s = d.slide("REPRODUIRE", "Tout est régénérable depuis le dépôt")
    d.bullets(s, ["src/extract.py → scores et vecteurs (~1 h CPU, graine 0)",
                  "src/evaluate.py → metrics.csv, roc.json (6 candidats × 2 protocoles, IC bootstrap)",
                  "src/costs.py → coûts, sensibilité, Monte-Carlo (hypothèses dans params.json, toutes sourcées ou signalées)",
                  "Prototype : démo glisser-déposer + simulateur de coûts (localhost:5050)",
                  "Journal des changements d'hypothèse daté dans le rapport de recherche"], size=19)
    d.save("pitch_technique.pptx")


# ====================================================================== grand public
def grand_public():
    d = Deck("Faux visages à l'inscription en ligne · Pitch décideur")
    s = d.slide("", "")
    d._txt(s, Inches(0.6), Inches(2.0), Inches(12), Inches(0.5), "< POUR LA DIRECTION />", 16, ACC, True)
    d._txt(s, Inches(0.6), Inches(2.6), Inches(12), Inches(2), ["Des visages fabriqués",
           "pour ouvrir des comptes chez nous"], 42, INK, True)
    d._txt(s, Inches(0.6), Inches(4.8), Inches(12), Inches(0.5), "Ce que ça coûte, et ce que nous proposons", 20, INK2)

    s = d.slide("L'ENJEU", "Un selfie ne prouve plus qu'une personne existe",
                "Raconter le parcours d'un fraudeur en 30 secondes.")
    d.bullets(s, ["Pour ouvrir un compte chez nous, il suffit d'une pièce d'identité et d'un selfie",
                  "Des outils gratuits fabriquent aujourd'hui un visage crédible en quelques secondes",
                  "Le fraudeur ouvre un compte sous une fausse identité, puis s'en sert pour faire transiter l'argent volé à d'autres",
                  "Le superviseur bancaire (ACPR) a publié en 2025 un rapport entier sur ces comptes et attend des banques qu'elles se protègent"], size=22)

    s = d.slide("SI ON NE FAIT RIEN", "Ce que ça nous coûte déjà",
                "Préciser : ce chiffre ne compte ni une éventuelle sanction, ni l'image de la banque.")
    d.big(s, 0.6, 2.0, 4.0, f"~{round(S['deepfakes_par_an'], -2):,.0f}".replace(",", " "), "tentatives par an avec un visage fabriqué", INK)
    d.big(s, 4.8, 2.0, 4.0, f"~{S['deepfakes_qui_passent_par_an']:.0f}", "réussissent et deviennent des comptes frauduleux", RED)
    d.big(s, 9.0, 2.0, 4.0, eur(A["total_horizon"]).replace(",62", ",6"), "de pertes sur 3 ans", RED)
    d._txt(s, Inches(0.6), Inches(5.2), Inches(12), Inches(1.2),
           "Et ce montant est un minimum : il ne compte ni une éventuelle sanction du superviseur, ni l'atteinte à notre réputation.", 18, INK2)

    s = d.slide("CE QUE NOUS AVONS APPRIS", "Trois enseignements",
                "Le troisième point est le plus important pour la décision.")
    d.bullets(s, ["Un outil que nous construirions nous-mêmes se ferait piéger dès que les fraudeurs changent de méthode de fabrication",
                  "Deux outils gratuits, utilisés ensemble, arrêtent près d'un faux visage sur deux, en ne dérangeant qu'un client honnête sur mille",
                  "Le piège : les fraudeurs sont rares. Si l'on vérifie un client honnête sur cent, on en dérange 8 000 par an pour 360 fraudeurs, et cela coûte plus cher que la fraude elle-même"], size=22)

    s = d.slide("TROIS CHOIX", "Ce que coûte chaque choix sur 3 ans",
                "La barre bleue est notre recommandation, sous conditions.")
    d.image(s, FIG / "public_options.png", 0.8, 1.8, w=8.4)
    d.bullets(s, [f"Contrôle automatique : {eur(B1['gain_vs_inaction'])} d'économie sur 3 ans".replace("0,42 M€", "420 000 €"),
                  "Acheter un service spécialisé : trop cher au prix actuel, intéressant seulement à 0,30 € par vérification"], x=9.4, y=2.2, w=3.6, size=16)

    s = d.slide("NOTRE RECOMMANDATION", "Tester 3 mois en silence, puis décider",
                "Le test silencieux ne gêne aucun client. On décide avec des conditions écrites aujourd'hui.")
    d.bullets(s, ["Pendant 3 mois, le contrôle tourne en arrière-plan : aucun client n'est bloqué ni retardé",
                  "Nos analystes vérifient chaque semaine les dossiers les plus suspects",
                  "On ne généralise que si quatre conditions sont réunies :",
                  "  au plus 2 clients honnêtes dérangés sur 1 000",
                  "  au moins 30 % des faux arrêtés, même fabriqués avec des outils récents",
                  "  aucun groupe de clients plus souvent dérangé que les autres",
                  "  une perte réelle par compte frauduleux d'au moins 650 €",
                  "Coût du test : environ 100 000 €. Gain attendu ensuite : environ 420 000 € sur 3 ans"], size=19)

    s = d.slide("CE QUE NOUS PROTÉGEONS", "Qui y gagne, qui pourrait y perdre",
                "Terminer par la décision attendue.")
    d.bullets(s, ["Y gagnent : les personnes dont l'identité est volée, et les victimes d'escroqueries dont l'argent transite par ces comptes",
                  "Pourraient y perdre : les clients honnêtes vérifiés à tort. C'est pourquoi chaque dossier suspect est revu par une personne, jamais refusé automatiquement",
                  "Nous vérifierons qu'aucun groupe de clients n'est plus souvent dérangé que les autres"], size=21)
    d._txt(s, Inches(0.6), Inches(5.6), Inches(12), Inches(0.8),
           "Décision attendue aujourd'hui : lancer le test silencieux de 3 mois.", 24, ACC, True)
    d.save("pitch_grand_public.pptx")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    technique()
    grand_public()
