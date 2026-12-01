# Rapport de recherche et de risque

**Faux visages à l'inscription bancaire en ligne : quel est le risque, et un détecteur automatique le réduit-il ?**

Projet Epitech D-DAT-904 « Data to Decision » · Groupe : _[noms des membres]_ · Version du 30/11/2026 · Analyse valide à cette date

---

## 1. Cadrage

### 1.1 Le risque

Pour ouvrir un compte en ligne, un client photographie sa pièce d'identité puis prend un selfie. Un prestataire compare les deux visages et vérifie que la personne est présente. Depuis 2023, des outils grand public permettent de **fabriquer un visage** (génération complète par un GAN ou un modèle de diffusion) ou de **remplacer un visage** dans une image (face swap). Un fraudeur peut ainsi ouvrir un compte sous une identité inventée ou volée, puis s'en servir comme compte « rebond » pour recevoir et faire transiter l'argent d'escroqueries. L'ACPR consacre en juillet 2025 un rapport entier à ces comptes rebonds et attend des établissements une vérification d'identité à distance plus stricte.

**Risque de l'inaction, du point de vue du décideur** : _« Si je ne fais rien, chaque faux visage qui passe notre vérification actuelle devient un compte frauduleux. Je paie la perte, et je m'expose à l'ACPR pour défaut de vigilance à l'entrée en relation. »_

### 1.2 Le décideur et la situation actuelle

- **Décideur** : la responsable fraude et conformité de l'entrée en relation d'une banque en ligne **fictive**, d'environ 840 000 inscriptions par an (ordre de grandeur d'une néobanque en France).
- **Situation actuelle** : vérification par pièce d'identité et selfie via un prestataire, **sans couche dédiée** à la détection des visages fabriqués. Les dossiers douteux partent en revue manuelle.
- **Décision qui dépend de la réponse** : ajouter ou non une détection automatique des visages fabriqués, la construire en interne ou l'acheter.

### 1.3 Hypothèse testable

> **La responsable de l'entrée en relation ajoute une détection automatique des visages fabriqués si, en envoyant au plus 1 % des clients honnêtes en revue manuelle, cette détection arrête au moins 50 % des faux visages d'un type qu'elle n'a jamais vu, et si son gain net sur 3 ans est positif avec nos hypothèses centrales.**

- **Grandeur mesurée** : le taux de détection des faux à 1 % de faux positifs (TPR@FPR=1 %), mesuré en protocole « type de faux jamais vu » (§3.3), puis le gain net en euros (§4.4).
- **Seuils** : 50 % de détection ; gain net > 0.
- **Ce qui rejette l'hypothèse** : moins de 50 % de détection sur un type de faux non vu, **ou** un gain net négatif ou nul. Un rejet n'est pas un échec : il change la décision (ne pas construire, acheter, ou attendre).
- **Variable cible** : pour chaque image, `1` si le visage est fabriqué ou manipulé, `0` s'il est réel.

**Pourquoi « type de faux jamais vu »** : un fraudeur ne choisit pas son générateur pour faire plaisir au détecteur. Un détecteur qui ne reconnaît que les faux qu'il a déjà vus ne protège pas longtemps.

### 1.4 Journal des changements d'hypothèse

| Date | Changement | Raison |
|---|---|---|
| 30/11/2026 | Hypothèse initiale formulée ci-dessus, avec « notre modèle v1 » comme modèle testé | – |
| 01/12/2026 | Hypothèse **rejetée** pour notre modèle v1 (§4.3). Ajout de deux variantes **après** lecture des résultats par set : « notre modèle v2 » et la combinaison des deux détecteurs publics | Chaque détecteur public échoue sur un set différent : les combiner est l'idée suivante naturelle. Ces variantes ne sont **pas** pré-enregistrées ; leurs résultats sont donc exploratoires |
| 01/12/2026 | Point de fonctionnement du calcul de coûts : 0,1 % de clients honnêtes en revue au lieu de 1 % | À 1 %, plus de 8 000 clients honnêtes par an partent en revue pour environ 360 faux : aucune option n'est rentable (§4.4). Le seuil de l'hypothèse (1 %) n'est **pas** modifié |

---

## 2. Données

### 2.1 Sources

| Source | Ce qu'on en tire | Licence | Extraction |
|---|---|---|---|
| Kaggle « Real & Fake Images Dataset for image forensics » (S. Ardeshna, v1, 04/09/2024) | Images réelles et fabriquées, étiquetées | Apache 2.0, **déclarée par l'auteur** | 30/11/2026, API Kaggle |
| Détecteur `dima806/deepfake_vs_real_image_detection` (Hugging Face) | Détecteur public évalué ; ses couches internes servent de base à notre modèle | Apache 2.0 | 30/11/2026 |
| Détecteur `buildborderless/CommunityForensics-DeepfakeDet-ViT` (CVPR 2025) | Détecteur public évalué | MIT | 30/11/2026 |
| Rapports Sumsub, Signicat, Entrust ; enquête KYC (GBG) ; Equifax ; ACPR ; ANSSI | Volumes, taux de fraude, coûts | publications publiques | 30/11/2026 |

**Licence en amont** : l'auteur du dataset ne cite **aucune source** pour ses images. Les visages réels proviennent très probablement de bases publiques de photos de visages, dont les licences (souvent non commerciales) ne sont pas reprises. **Conséquence** : utilisation limitée à ce projet pédagogique ; aucune image n'est redistribuée dans le dépôt. Une banque réelle devrait constituer son propre jeu de données, avec une base légale.

### 2.2 Audit

| | Real | Fake |
|---|---|---|
| Train (par sous-dataset) | 20 000 | 20 000 |
| Validation | ~6 200 | ~6 160 |
| Test | ~2 600 | ~2 620 |

- **4 sous-datasets** (`Data Set 1` à `4`), avec des effectifs quasi identiques mais des **types de faux différents** (constat visuel, §2.3).
- **Format** : JPG 256×256 dans les deux classes. Le modèle ne peut donc pas tricher sur le format ou la taille, un biais classique de ces datasets.
- **Équilibre** : 50 % / 50 %. Dans la réalité, les faux visages sont **rares** (de l'ordre de 0,1 % des inscriptions, §4.1). Les métriques ci-dessous sont donc des taux par classe (taux de détection, taux de faux positifs), qui restent valides quel que soit le déséquilibre. L'accuracy, elle, ne l'est pas.
- **Ce qui est réellement enregistré** : l'étiquette réel / faux, rien d'autre. Ni le générateur, ni sa version, ni la date, ni la source des images réelles. **La grandeur qui nous intéresse (« un fraudeur a utilisé un visage fabriqué pour s'inscrire ») n'est qu'approchée** : ce sont des images de visages, pas de vrais selfies d'inscription.
- **Données personnelles** : les images réelles sont des visages de personnes identifiables. Nous n'en gardons que des scores et des vecteurs numériques (§3.1). Aucune image n'est versée, et les noms de fichiers ne contiennent pas de nom de personne.

### 2.3 Les quatre types de faux

_(Pas de planche d'exemples dans le dépôt : les images réelles sont des visages de personnes identifiables. La planche est montrée en soutenance seulement.)_

- **Sets 1 et 4** : photos prises sur le vif, cadrages variés. Les faux ressemblent à des visages **manipulés** (face swap, retouches), souvent flous ou pixellisés.
- **Sets 2 et 3** : portraits **cadrés et alignés**, de bonne qualité. Les faux ressemblent à des visages **entièrement générés**, sans défaut visible à l'œil nu.

### 2.4 Biais qui peuvent fausser nos conclusions

1. **Générateurs inconnus et anciens** : le dataset date au plus tard de 2024. Les fraudeurs de 2026 utilisent des outils plus récents. Nos taux de détection sont donc **probablement optimistes** face aux attaques actuelles.
2. **Images, pas parcours d'inscription** : une vraie attaque passe aussi par l'injection d'un flux vidéo (caméra virtuelle). Une image fixe ne teste pas cette voie.
3. **Recouvrement possible avec l'entraînement des détecteurs publics** : `dima806` est quasi parfait sur les sets 1 et 4 (§4.2). Il est probable qu'il ait été entraîné sur des images de la même origine. Ses scores sur ces sets ne mesurent donc pas sa capacité à généraliser.
4. **Représentativité des visages réels** : âge, couleur de peau, conditions de prise de vue. Un détecteur qui envoie plus souvent en revue un groupe de clients honnêtes crée une **discrimination indirecte**. Le dataset ne contient aucune variable permettant de le mesurer : c'est une limite à lever avant tout déploiement.

---

## 3. Méthode

### 3.1 Pipeline

1. **Échantillon fixe** (graine 0) : par sous-dataset, 1 000 images par classe tirées du train, 500 par classe tirées du test. Au total 8 000 images d'entraînement et 4 000 de test. Le test n'est jamais utilisé pour entraîner ni pour régler quoi que ce soit.
2. **Extraction** (`src/extract.py`) : pour chaque image, le score « faux » des deux détecteurs publics, le vecteur interne de `dima806` (768 nombres) et le profil spectral de Fourier (64 nombres).
3. **Modèles comparés** (`src/evaluate.py`) :

| Modèle | Ce que c'est | Rôle |
|---|---|---|
| Règle actuelle | aucune détection dédiée | **référence sans modèle** imposée par le sujet |
| Baseline Fourier | régression logistique sur le spectre de l'image | référence naïve sans deep learning |
| dima806 | détecteur public, utilisé tel quel | « acheter / télécharger sur étagère » |
| CommunityForensics | détecteur public entraîné sur 4 803 générateurs | idem |
| **Notre modèle** | régression logistique sur le vecteur interne de dima806, entraînée sur nos 4 types de faux | ce que l'équipe construit |

**Pourquoi ce choix pour notre modèle** : réentraîner un réseau complet demande un GPU (plusieurs heures par passe sur notre machine). Garder un réseau public figé et n'entraîner qu'une couche finale est la méthode standard quand on a peu de calcul. Elle est rapide, reproductible et peu sujette au sur-apprentissage.

4. **Information disponible au moment de la décision** : uniquement l'image soumise. Aucune variable future, aucun identifiant.

### 3.2 Métriques

- **AUC** : capacité à classer un faux au-dessus d'un vrai, indépendamment du seuil (0,5 = hasard, 1 = parfait). Intervalle de confiance à 95 % par bootstrap (300 tirages).
- **Taux de détection à 1 % et 5 % de faux positifs** : la métrique **métier**, qui répond à « si j'accepte d'envoyer 1 % de mes clients honnêtes en revue, quelle part des faux j'arrête ? ».
- Accuracy équilibrée au seuil 0,5, pour information seulement.

### 3.3 Deux protocoles

- **« Connu »** : entraînement sur les 4 sets, test sur les tests des 4 sets. Les faux du test viennent des mêmes générateurs que ceux de l'entraînement.
- **« Inconnu » (leave-one-set-out)** : on entraîne sur 3 sets et on teste sur le 4ᵉ, quatre fois. Cela simule un fraudeur qui arrive avec un générateur nouveau. **C'est ce protocole qui tranche l'hypothèse.**

C'est la « vérification sur plusieurs découpages » demandée par le sujet : un avantage qui n'apparaît que dans un seul découpage n'est pas retenu.

---

## 4. Résultats

Tous les chiffres viennent de `results/metrics.csv`, `results/costs.csv` et `results/summary.json`, régénérables avec `src/evaluate.py` et `src/costs.py`. Test : 4 000 images (500 réelles et 500 fausses par set), jamais utilisées pour entraîner.

### 4.1 Ordre de grandeur du risque

Avec nos hypothèses centrales (`params.json`) : 840 000 inscriptions par an × 2,2 % de tentatives de fraude × 6,5 % de faux visages ≈ **1 200 tentatives par faux visage et par an**, dont environ **360 passent** le contrôle actuel (hypothèse de 30 %, non sourcée). À 1 500 € de perte par compte, **l'inaction coûte environ 540 k€ par an, soit 1,62 M€ sur 3 ans**.

Le point décisif, c'est la rareté : environ **1 faux visage pour 2 300 clients honnêtes**. Un détecteur qui signale 1 % des clients honnêtes envoie environ 8 200 clients honnêtes en revue par an pour arrêter au mieux 360 fraudeurs. C'est pourquoi la métrique métier est le taux de détection à **très faible** taux de faux positifs, et pas l'AUC.

### 4.2 Performance de classement (AUC)

![AUC, type de faux jamais vu](figures/auc_inconnu.png)

| AUC, protocole « inconnu » | Set 1 | Set 2 | Set 3 | Set 4 | **4 sets** [IC 95 %] |
|---|---|---|---|---|---|
| Règle actuelle | 0,50 | 0,50 | 0,50 | 0,50 | 0,50 |
| Baseline Fourier | 0,57 | 0,50 | 0,49 | 0,61 | 0,54 [0,52–0,56] |
| dima806 (public) | 0,98 | **0,55** | 0,73 | 1,00 | 0,87 [0,86–0,88] |
| CommunityForensics (public) | 0,69 | **1,00** | 0,74 | **0,54** | 0,71 [0,69–0,72] |
| **Notre modèle v1** | 0,98 | **0,57** | 0,88 | 0,99 | **0,86 [0,85–0,87]** |
| Notre modèle v2 *(exploratoire)* | 0,99 | 0,57 | 0,99 | 1,00 | 0,89 [0,88–0,90] |
| 2 publics combinés *(exploratoire)* | 1,00 | 1,00 | 0,98 | 1,00 | 0,99 [0,98–0,99] |

Ce qu'on lit :

1. **La baseline Fourier ne fait pas mieux que le hasard** (0,54). Les faux de ce dataset ne laissent pas de trace évidente dans le spectre de l'image : il faut un réseau entraîné.
2. **Chaque détecteur public a un angle mort, et ce n'est pas le même.** dima806 est quasi parfait sur les sets 1 et 4 mais au niveau du hasard sur le set 2 ; CommunityForensics est quasi parfait sur le set 2 mais au niveau du hasard sur le set 4. Un « 0,99 » affiché par un fournisseur ne dit rien sur **vos** fraudeurs.
3. **Notre modèle v1 n'apprend pas à reconnaître un générateur qu'il n'a jamais vu.** Entraîné sur les sets 1, 3 et 4, il tombe à 0,57 sur le set 2. Avec les 4 sets dans l'entraînement (protocole « connu »), il atteint 0,94. L'écart (0,94 → 0,86) mesure exactement la perte face à un type de faux nouveau.

### 4.3 Test de l'hypothèse

![Faux arrêtés à 1 % de faux positifs, type de faux jamais vu](figures/detection_fpr1_inconnu.png)

| Taux de faux arrêtés à 1 % de clients honnêtes en revue, protocole « inconnu » | Set 1 | Set 2 | Set 3 | Set 4 | 4 sets |
|---|---|---|---|---|---|
| **Notre modèle v1** | 46 % | **3 %** | 32 % | 89 % | **14 %** |
| Notre modèle v2 *(exploratoire)* | 86 % | 5 % | 74 % | 94 % | 15 % |
| dima806 | 87 % | 2 % | 20 % | 99 % | 35 % |
| CommunityForensics | 30 % | 99 % | 63 % | 3 % | 47 % |
| 2 publics combinés *(exploratoire)* | 99 % | 98 % | 81 % | 99 % | 78 % |
| Baseline Fourier | 0 % | 1 % | 1 % | 1 % | 1 % |

**Verdict : l'hypothèse est rejetée pour notre modèle.** Face à un type de faux qu'il n'a jamais vu, il arrête 14 % des faux, loin des 50 % visés, et seulement 3 % sur le set 2. Il dépasse 50 % sur un seul des quatre découpages (set 4). Selon la règle fixée avant l'expérience, l'avantage n'est pas établi.

_Note de méthode_ : la colonne « 4 sets » du protocole « inconnu » met en commun les sorties de 4 modèles différents (un par set exclu), avec un seul seuil. Elle reproduit la réalité d'un déploiement (un seul seuil pour tous les fraudeurs), mais pénalise les modèles dont les scores ne sont pas calibrés de la même façon d'un set à l'autre. La moyenne des 4 sets (43 % pour v1) reste aussi sous le seuil.

**Ce que le rejet change pour la décision** : construire en interne un détecteur entraîné sur les faux d'aujourd'hui ne protège pas contre les faux de demain. Il faut soit une solution dont on peut vérifier la robustesse à de nouveaux générateurs, soit un dispositif qui se met à jour en continu.

### 4.4 Résultat exploratoire : combiner les deux détecteurs publics

Garder le plus méfiant des deux détecteurs publics (« 2 publics combinés ») arrête **45 % des faux [IC 95 % : 40–57 %] avec seulement 0,1 % de clients honnêtes en revue**, et 78 % à 1 %.

**Deux réserves, à dire au même niveau que le résultat :**

1. **Ce n'est pas un test sur un générateur inconnu.** Chaque set semble « connu » d'au moins un des deux détecteurs : ils ont probablement été entraînés sur des images d'origine proche. Nous ne connaissons pas leurs données d'entraînement, donc nous ne pouvons pas les tester en protocole « inconnu ». Face à un générateur absent des deux, rien ne garantit ce score.
2. **À 0,1 % de faux positifs, l'estimation repose sur 2 images honnêtes signalées sur 2 000.** L'intervalle de confiance (40–57 %) ne couvre que l'aléa d'échantillonnage, pas un changement de population (vrais selfies, autres appareils, autres visages).

### 4.5 Ce que vaut chaque détecteur en euros

![Coût total sur 3 ans par option](figures/couts_options.png)

Calcul de `src/costs.py` à 0,1 % de clients honnêtes en revue, horizon 3 ans :

| Option | Faux arrêtés | Revues / an | Coût sur 3 ans | Gain vs inaction |
|---|---|---|---|---|
| A. Ne rien faire | 0 % | 0 | 1,62 M€ | – |
| B. Détecteur + revue — notre modèle v1 | 1 % | 825 | 1,91 M€ | **−0,28 M€** |
| B. Détecteur + revue — notre modèle v2 | 1 % | 824 | 1,91 M€ | −0,29 M€ |
| **B. Détecteur + revue — 2 publics combinés** | **45 %** | **985** | **1,20 M€** | **+0,42 M€** |
| B. Détecteur + revue — dima806 seul | 14 % | 873 | 1,70 M€ | −0,07 M€ |
| B. Détecteur + revue — baseline Fourier | 0 % | 822 | 1,92 M€ | −0,30 M€ |
| C. Fournisseur externe (performances supposées) | 85 % | 8 522 | 3,47 M€ | −1,85 M€ |

- L'écart entre « 2 publics combinés » (+0,42 M€) et ses références, dima806 seul (−0,07 M€) et Fourier (−0,30 M€), mesure ce que vaut la combinaison : **environ 0,5 à 0,7 M€ sur 3 ans**.
- Notre modèle v1 a une **valeur négative** à ce seuil : il coûte plus qu'il ne rapporte.
- L'option C est plombée par son prix par contrôle (0,8 € × 840 000 inscriptions = 670 k€/an), qui dépasse à lui seul la perte annuelle de l'inaction (540 k€).

### 4.6 Incertitude

![Sensibilité du gain net de l'option recommandée](figures/sensibilite.png)

- **La perte par compte frauduleux domine tout** : de −0,16 M€ (300 €/compte) à +6,1 M€ (13 000 €/compte). **Seuil de rentabilité : 650 € de perte par compte.**
- Viennent ensuite la part des faux qui passent le contrôle actuel (hypothèse non sourcée) et le volume d'inscriptions.
- **Simulation Monte-Carlo** (5 000 tirages, toutes les hypothèses tirées en même temps entre leurs bornes basse et haute, taux de détection tiré dans son intervalle de confiance) : **probabilité de gain positif 97 %**, gain médian 1,8 M€, intervalle à 90 % de **+0,1 M€ à +7,4 M€**. La médiane dépasse le scénario central car la fourchette de perte par compte est très asymétrique (300 € à 13 000 €).
- Ces probabilités ne couvrent **pas** la réserve n° 1 du §4.4 (un nouveau générateur inconnu des deux détecteurs) : c'est le risque principal, et il n'est pas chiffrable avec nos données.

---

## 5. Limites

| Limite | Effet probable | Ce qui la lèverait |
|---|---|---|
| Images de visages, pas de vrais selfies d'inscription | Performances réelles inconnues ; les attaques par injection vidéo ne sont pas testées | Pilote en mode observation sur le trafic réel (rapport stratégique) |
| Générateurs non documentés, au plus tard de 2024 | Détection probablement surestimée face aux outils de 2026 | Jeu de test constitué avec des générateurs récents et datés |
| Données d'entraînement des détecteurs publics inconnues | Le score « 2 publics combinés » peut venir d'un recouvrement | Test sur un générateur dont on sait qu'il est absent des deux |
| 2 000 images honnêtes en test | Taux de faux positifs à 0,1 % très imprécis | Mesure sur 100 000+ inscriptions réelles en mode observation |
| Seuil de 0,1 % calculé sur les images de test (`results/seuil.json`) | Le taux de détection à ce seuil est légèrement optimiste, car le seuil est réglé sur les mêmes images | Recalibrer le seuil sur le trafic réel en phase d'observation |
| Aucune variable démographique | Équité non mesurable | Test d'équité sur un échantillon représentatif |
| Hypothèses de coût non sourcées (part des faux qui passent, perte centrale, abandon) | Gain en euros incertain | Données internes de la banque : pertes réelles par compte frauduleux |

Le modèle établit **de quoi dépend l'estimation** ; il ne prouve pas qu'un détecteur ferait baisser la fraude d'autant. Les fraudeurs s'adaptent : un dispositif qui arrête 45 % des faux aujourd'hui peut en arrêter beaucoup moins dans six mois.

## 6. Conclusion pour le rapport stratégique

1. L'hypothèse pré-enregistrée est **rejetée** : un détecteur entraîné par l'équipe ne reconnaît pas un type de faux qu'il n'a jamais vu.
2. Un résultat exploratoire est **prometteur mais non démontré** : la combinaison de deux détecteurs publics, à seuil très strict, serait rentable dans 97 % des scénarios de coût simulés, sous réserve qu'elle tienne face aux générateurs réellement utilisés par les fraudeurs.
3. La bonne décision n'est donc ni « déployer » ni « ne rien faire », mais **mesurer avant de décider** : c'est l'objet de la recommandation.

---

### Annexe — reproduire les chiffres

```bash
.venv/bin/python src/extract.py --n-train 1000 --n-test 500   # ~1 h CPU
.venv/bin/python src/evaluate.py                              # metrics.csv, roc.json
.venv/bin/python src/costs.py --protocole inconnu             # costs.csv, sensitivity.csv, summary.json
.venv/bin/python src/figures.py                               # rapports/figures/*.png
```

Graine aléatoire fixée à 0 partout. Environnement : Python 3.12, torch 2.2.2, transformers 4.49, scikit-learn 1.5.2 (`requirements.txt`).

### Sources

- ACPR, *Rapport sur la prévention des comptes rebonds*, juillet 2025 — https://acpr.banque-france.fr/system/files/2025-07/20250717_Rapport_blanchiment_comptes_rebonds.pdf
- Entrust, *2025 Identity Fraud Report* (communiqué du 19/11/2024) — https://www.entrust.com/company/newsroom/deepfake-attacks-strike-every-five-minutes-amid-244-surge-in-digital-document-forgeries
- Sumsub, *Identity Fraud Report 2025-2026* ; Signicat, étude sur les deepfakes, via des résumés secondaires — à confirmer sur les rapports originaux
- Coût d'une revue KYC, enquête citée par GBG — https://www.gbg.com/en-us/blog/kyc-cost/ et https://www.corporatecomplianceinsights.com/kyc-review-cost-survey-2023/
- Perte par identité synthétique (Equifax, janv. 2026), via https://www.biia.com/synthetic-identity-fraud-statistics-2026
- Volume d'inscriptions : https://www.francetransactions.com/le-saviez-vous/classement-banques-lignes-nombre-clients.html
- ANSSI, référentiel PVID v1.1 — https://cyber.gouv.fr/sites/default/files/document/PVID_referentiel-exigences_v1.1.pdf
- AI Act, annexe III — https://ai-act-service-desk.ec.europa.eu/en/ai-act/annex-3
- Dataset : https://www.kaggle.com/datasets/shivamardeshna/real-and-fake-images-dataset-for-image-forensics
- Détecteurs : https://huggingface.co/dima806/deepfake_vs_real_image_detection ; https://huggingface.co/buildborderless/CommunityForensics-DeepfakeDet-ViT (Park & Owens, *Community Forensics*, CVPR 2025)
