# Data to Decision — Faux visages à l'inscription bancaire en ligne

> **En une phrase** : ne rien faire coûte environ 1,6 M€ sur 3 ans ; notre hypothèse (un détecteur maison robuste aux nouveaux faux) est **rejetée** ; la combinaison de deux détecteurs publics à seuil strict serait rentable (+0,42 M€, positif dans 97 % des scénarios), à confirmer par 3 mois d'observation sur le trafic réel.

Projet Epitech D-DAT-904. **Question** : une banque en ligne doit-elle ajouter une détection automatique des visages fabriqués (deepfakes, visages générés) à la vérification d'identité de ses nouveaux clients, et combien coûte le fait de ne rien faire ?

La banque étudiée est **fictive**. Les chiffres de marché viennent de sources publiques citées dans `params.json`. Les performances des détecteurs sont **mesurées** sur des images de test jamais vues.

## Contenu

| Chemin | Rôle |
|---|---|
| `rapports/rapport_recherche.md` | Rapport de recherche et de risque : cadrage, données, méthode, résultats |
| `rapports/rapport_strategique.md` | Rapport stratégique : options, coûts, recommandation, éthique |
| `soutenance/pitch_technique.pptx` | Support du pitch technique (12 diapos, notes de présentation incluses) |
| `soutenance/pitch_grand_public.pptx` | Support du pitch grand public (7 diapos, aucun terme technique) |
| `soutenance/make_decks.py` | Régénère les deux supports à partir de `results/` |
| `app.py`, `index.html` | Démo : déposer une image → vrai / faux + carte de chaleur. Par défaut, combinaison des deux détecteurs publics au seuil de 0,1 % de faux positifs (`results/seuil.json`) ; `--seul` pour dima806 seul |
| `simulateur.html` | Prototype interactif : faire varier les hypothèses de coût |
| `params.json` | **Toutes** les hypothèses de coût, avec fourchette et source |
| `src/extract.py` | Étape 1 : scores et caractéristiques des images de l'échantillon |
| `src/evaluate.py` | Étape 2 : comparaison des détecteurs (→ `results/metrics.csv`, `results/roc.json`) |
| `src/costs.py` | Étape 3 : coût des options, sensibilité, Monte-Carlo (→ `results/costs.csv`, `results/sensitivity.csv`, `results/summary.json`) |
| `src/figures.py` | Étape 4 : figures des rapports (→ `rapports/figures/`) |
| `train.py`, `bench_pretrained.py` | Exploration : audit, baseline, fine-tuning EfficientNet, premier test des modèles publics |

## Régénérer les résultats

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt
# 1. données (compte Kaggle requis, token dans ~/.kaggle/access_token — ne jamais le verser)
.venv/bin/kaggle datasets download shivamardeshna/real-and-fake-images-dataset-for-image-forensics --unzip -p dataset
# 2. pipeline (~1 h sur CPU pour l'étape 1)
.venv/bin/python src/extract.py --n-train 1000 --n-test 500
.venv/bin/python src/evaluate.py
.venv/bin/python src/costs.py --protocole inconnu
.venv/bin/python src/figures.py
.venv/bin/python soutenance/make_decks.py
# 3. prototype : http://localhost:5050 (démo) et http://localhost:5050/simulateur
.venv/bin/python app.py
```

Les étapes 2 et 3 tournent en quelques secondes. `results/metrics.csv` et `results/roc.json` sont versés, donc `src/costs.py` et le simulateur fonctionnent **sans** retélécharger les images.

Environnement testé : macOS Intel, Python 3.12, torch 2.2.2 (dernière version pour Mac Intel, d'où `numpy<2`).

## Sources de données

| Source | Origine | Licence | Date d'extraction | Usage |
|---|---|---|---|---|
| Real & Fake Images Dataset for image forensics | Kaggle, `shivamardeshna/real-and-fake-images-dataset-for-image-forensics`, v1 du 04/09/2024 | Apache 2.0 (déclarée par l'auteur) | 30/11/2026 | Images de test et d'entraînement. **Non versé** : contient des visages de personnes réelles |
| dima806/deepfake_vs_real_image_detection | Hugging Face | Apache 2.0 | 30/11/2026 | Détecteur public évalué, et extracteur de caractéristiques pour notre modèle |
| buildborderless/CommunityForensics-DeepfakeDet-ViT | Hugging Face (article CVPR 2025) | MIT | 30/11/2026 | Détecteur public évalué |
| Chiffres de fraude, de coûts et de volumes | Sumsub, Signicat, Entrust, enquêtes KYC (GBG / Corporate Compliance Insights), Equifax, ACPR, ANSSI | publications publiques | 30/11/2026 | Hypothèses de `params.json`, voir le champ `source` de chacune |

**Limites connues du dataset**, détaillées dans le rapport de recherche : la provenance des images réelles et le générateur des faux ne sont pas documentés par l'auteur ; les 4 sous-datasets correspondent à des types de faux différents.

## Ce qui n'est pas versé

Aucune image, aucune donnée personnelle, aucun poids de modèle, aucune clé d'API (voir `.gitignore`).
