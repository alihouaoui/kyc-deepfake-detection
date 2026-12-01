# Data to Decision — Faux visages à l'inscription bancaire en ligne

> **En une phrase** : ne rien faire coûte environ 1,6 M€ sur 3 ans ; notre hypothèse (un détecteur maison robuste aux nouveaux faux) est **rejetée** ; la combinaison de deux détecteurs publics à seuil strict serait rentable (+0,42 M€, positif dans 97 % des scénarios), à confirmer par 3 mois d'observation sur le trafic réel.

Projet Epitech D-DAT-904 « Data to Decision ».

## Problématique

> **Face à la montée des visages fabriqués par IA, une banque en ligne doit-elle ajouter une détection automatique des faux visages à la vérification d'identité (KYC) de ses nouveaux clients, et combien lui coûte le fait de ne rien faire ?**

- **Contexte** : à l'inscription en ligne, le client envoie un selfie et une pièce d'identité. Des fraudeurs remplacent leur visage par un visage généré ou manipulé pour ouvrir des comptes (mules, crédits non remboursés, blanchiment).
- **Hypothèse testée**, fixée avant les mesures : un détecteur entraîné sur des faux connus arrête **au moins 50 %** des faux **d'un type jamais vu**, en n'envoyant en revue que **1 % au plus** des vrais clients.
- **Décision à éclairer** : A. ne rien faire, B. ajouter un détecteur, C. passer par un fournisseur externe.
- **Réponse courte** : hypothèse **rejetée** (14 % des faux arrêtés) ; l'option B, avec deux détecteurs publics combinés à seuil strict, serait rentable (+0,42 M€ sur 3 ans), à confirmer par 3 mois d'observation.

La banque étudiée est **fictive**. Les chiffres de marché viennent de sources publiques citées dans `params.json`. Les performances des détecteurs sont **mesurées** sur des images de test jamais vues.

## Données utilisées

**Source** : Kaggle, [Real & Fake Images Dataset for image forensics](https://www.kaggle.com/datasets/shivamardeshna/real-and-fake-images-dataset-for-image-forensics) (`shivamardeshna`, v1 du 04/09/2024, licence Apache 2.0 déclarée par l'auteur), téléchargé le 30/11/2026. Images de visages **réels** et **faux**, JPG 256×256, classes équilibrées.

Le dataset est découpé en 4 sous-datasets, chacun avec un **type de faux différent**, ce qui permet de tester un détecteur sur un type de faux qu'il n'a jamais vu :

| Sous-dataset | Type de faux (constat visuel) | Train (réel / faux) | Validation | Test |
|---|---|---|---|---|
| Set 1 | photos sur le vif, visages **manipulés** (face swap, retouches) | 20 000 / 20 000 | ~6 200 / ~6 160 | ~2 600 / ~2 620 |
| Set 2 | portraits cadrés, visages **entièrement générés** | 20 000 / 20 000 | ~6 200 / ~6 160 | ~2 600 / ~2 620 |
| Set 3 | portraits cadrés, visages **entièrement générés** | 20 000 / 20 000 | ~6 200 / ~6 160 | ~2 600 / ~2 620 |
| Set 4 | photos sur le vif, visages **manipulés** | 20 000 / 20 000 | ~6 200 / ~6 160 | ~2 600 / ~2 620 |

**Ce que nous avons réellement utilisé** (`src/extract.py`, tirage aléatoire fixe, graine 0) :

| | Par set et par classe | Total |
|---|---|---|
| Entraînement (dossier `train/`) | 1 000 réels + 1 000 faux | **8 000 images** |
| Test (dossier `test/`, jamais vu à l'entraînement) | 500 réels + 500 faux | **4 000 images** |

Le dossier `validation/` n'est pas utilisé. Pour chaque image, on garde seulement des nombres : le score « faux » des deux détecteurs publics, un vecteur de 768 valeurs et un profil de fréquences (FFT). Les images elles-mêmes ne sortent jamais de la machine.

**Limites** : le dataset n'indique ni le générateur des faux, ni leur date, ni l'origine des photos réelles ; ce sont des photos de visages, pas de vrais selfies d'inscription ; les faux datent au plus tard de 2024, donc nos taux de détection sont probablement **optimistes** face aux outils de 2026. Détails au §2 du rapport de recherche.

Pour retrouver les données : `kaggle datasets download shivamardeshna/real-and-fake-images-dataset-for-image-forensics --unzip -p dataset` (voir « Régénérer les résultats »).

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

## Ce qui n'est pas versé

Aucune image, aucune donnée personnelle, aucun poids de modèle, aucune clé d'API (voir `.gitignore`).
