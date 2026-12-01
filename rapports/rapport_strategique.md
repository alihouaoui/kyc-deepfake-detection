# Rapport stratégique

**Faux visages à l'inscription en ligne : ne rien faire coûte 1,6 M€ sur 3 ans. Nous recommandons de mesurer pendant 3 mois avant d'investir.**

À l'attention de la direction fraude et conformité d'une banque en ligne (fictive) · Projet Epitech D-DAT-904 · Groupe : _[noms]_ · 30/11/2026 · Analyse valide à cette date

---

## 1. La situation en une page

**Le problème.** Pour ouvrir un compte en ligne, un client envoie sa pièce d'identité et un selfie. Des fraudeurs envoient un visage **fabriqué** par une IA, ou le visage d'une autre personne retouché, pour ouvrir des comptes sous une fausse identité. Ces comptes servent ensuite à faire transiter l'argent d'escroqueries (les « comptes rebonds », sujet d'un rapport de l'ACPR en juillet 2025). Notre vérification actuelle n'a pas de contrôle dédié à ces faux visages.

**Ce que coûte l'inaction.** Avec 840 000 inscriptions par an, nous estimons à environ **1 200 le nombre de tentatives par faux visage chaque année, dont environ 360 réussissent**. À 1 500 € de perte par compte frauduleux, **ne rien faire coûte environ 540 k€ par an, soit 1,62 M€ sur 3 ans**. Ce chiffre ne compte ni l'éventuelle sanction de l'ACPR, ni l'atteinte à la réputation : il est **sous-estimé**.

**Ce que nous avons testé.** Nous avons mesuré cinq façons de repérer un faux visage sur 4 000 images jamais vues, réparties en quatre familles de faux. Nous avons ensuite traduit chaque résultat en euros (rapport de recherche, §4).

**Les trois constats qui comptent :**

1. **Le détecteur construit par l'équipe ne tient pas face à une famille de faux qu'il n'a jamais vue** : il n'en arrête que 14 % au lieu des 50 % visés, et 3 % sur la famille la plus réaliste. L'hypothèse de départ est **rejetée**.
2. **Deux détecteurs gratuits et publics, combinés, arrêtent 45 % des faux** en ne dérangeant qu'**1 client honnête sur 1 000**. Ce résultat est exploratoire : il n'a pas été testé sur une famille de faux inconnue des deux détecteurs.
3. **Le vrai coût caché, ce sont les clients honnêtes vérifiés à tort.** Les faux sont rares (1 pour 2 300 clients honnêtes). À 1 % de clients honnêtes signalés, on en dérange 8 200 par an pour 360 fraudeurs, et aucune solution n'est rentable. Tout se joue sur un réglage très strict.

**Notre recommandation** (détail au §3) : **brancher la combinaison des deux détecteurs publics en mode observation pendant 3 mois**, sans aucun effet sur les clients, pour mesurer ses vraies performances sur notre trafic. Ensuite, la passer en production **seulement si quatre critères chiffrés sont atteints**. Coût de la phase d'observation : environ 100 k€ (intégration 60 k€, conformité 20 k€, 3 mois d'exploitation 9 k€, ~600 revues 14 k€). Gain attendu si elle est concluante : **+0,42 M€ sur 3 ans** dans notre scénario central, positif dans 97 % des scénarios simulés.

---

## 2. Trois options, même horizon (3 ans), mêmes hypothèses

Hypothèses : `params.json` (chaque chiffre y a une source ou est signalé comme une hypothèse d'équipe). Calcul : `src/costs.py`. Toutes les options sont réglées pour envoyer **0,1 %** des clients honnêtes en revue, sauf C, dont le taux est fixé par le fournisseur.

### Option A — Ne rien faire (référence)

| Poste | Par an | Sur 3 ans |
|---|---|---|
| Pertes sur ~360 comptes frauduleux × 1 500 € | 540 k€ | 1,62 M€ |
| Risque de sanction ACPR | non chiffré | non chiffré |
| **Total** | | **1,62 M€** |

### Option B — Ajouter une détection automatique, avec revue humaine des dossiers signalés

Chiffrée **avec le détecteur recommandé, puis avec ses références**, comme le demande la méthode :

| Variante | Faux arrêtés | Clients honnêtes vérifiés / an | Total 3 ans | **Gain vs A** |
|---|---|---|---|---|
| **B1. Deux détecteurs publics combinés** (recommandée) | 45 % | ~820 | 1,20 M€ | **+0,42 M€** |
| B2. Un seul détecteur public (référence « sur étagère ») | 14 % | ~820 | 1,70 M€ | −0,07 M€ |
| B3. Détecteur construit par l'équipe | 1 % | ~820 | 1,91 M€ | −0,28 M€ |
| B4. Règle simple sans IA (référence naïve) | 0 % | ~820 | 1,92 M€ | −0,30 M€ |

**Ce que vaut la combinaison** : l'écart entre B1 et ses références (B2, B4) est de **0,5 à 0,7 M€ sur 3 ans**.

Coûts de B1, séparés comme le demande la méthode :

| Nature | Poste | Montant |
|---|---|---|
| **Ponctuel** | Intégration des deux détecteurs dans le parcours (2 personnes × 3 mois) | 60 k€ |
| **Conformité ponctuelle** | Analyse d'impact RGPD, documentation, revue juridique, test d'équité | 20 k€ |
| **Récurrent** | Infrastructure, supervision, mise à jour des détecteurs | 25 k€ / an |
| **Conformité récurrente** | Audit annuel, tests trimestriels, mise à jour de l'analyse d'impact | 10 k€ / an |
| **Récurrent opérationnel** | ~985 revues manuelles × 24 € | 24 k€ / an |
| **Récurrent commercial** | Clients honnêtes qui abandonnent après une vérification (15 % × 150 €) | 18 k€ / an |
| **Pertes résiduelles** | ~196 faux qui passent encore × 1 500 € | 295 k€ / an |

### Option C — Acheter une brique anti-deepfake à un fournisseur spécialisé

| Hypothèse (non vérifiable) | Valeur |
|---|---|
| Prix par contrôle | 0,80 € × 840 000 inscriptions = 672 k€ / an |
| Faux arrêtés | 85 % |
| Clients honnêtes vérifiés | 1 % (~8 200 / an) |
| **Total 3 ans** | **3,47 M€, soit −1,85 M€ vs A** |

Le prix par contrôle dépasse à lui seul la perte annuelle de l'inaction. **L'option C ne devient intéressante que dans deux cas** : si le fournisseur descend à **0,30 € par contrôle avec 0,1 % de faux positifs** (gain ≈ +0,45 M€), ou si la perte réelle par compte frauduleux dépasse **5 000 €** (gain ≈ +1,4 M€). Ce sont deux points à négocier ou à mesurer, pas des faits.

---

## 3. Recommandation

### 3.1 Ce que nous recommandons

**Option B1 en deux temps : mesurer, puis décider.**

**Phase 1 — 3 mois d'observation (coût ≈ 100 k€).**
- Les deux détecteurs publics notent chaque selfie d'inscription. **Aucun client n'est bloqué ni retardé** : les scores sont seulement enregistrés.
- Chaque semaine, les analystes revoient les ~0,1 % de dossiers les plus suspects (≈ 200 dossiers par mois) pour savoir combien sont de vrais fraudeurs.
- En parallèle, on teste les détecteurs sur des faux visages produits avec **deux outils récents** que ni l'un ni l'autre n'a pu voir.

**Critères pour passer en production** (décidés maintenant, pour ne pas les ajuster après coup) :

| Critère | Seuil | Pourquoi |
|---|---|---|
| Clients honnêtes signalés sur notre trafic réel | ≤ 0,2 % | Au-delà, le coût des revues et des abandons efface le gain |
| Faux arrêtés sur les deux outils récents | ≥ 30 % | Preuve minimale que la combinaison ne dépend pas seulement de ce qu'elle a déjà vu |
| Écart de signalement entre groupes de clients (test d'équité) | ≤ 1,5 fois | Éviter une discrimination indirecte |
| Perte moyenne réelle par compte frauduleux, d'après nos données internes | ≥ 650 € | En dessous, l'option B1 n'est plus rentable |

**Phase 2 — production**, si les quatre critères sont atteints : seuil à 0,1 %, revue humaine de chaque dossier signalé, tests trimestriels sur de nouveaux outils de fabrication de visages.

**Si un critère échoue** : on n'investit pas dans B1. On rouvre la négociation de l'option C avec un objectif de prix (≤ 0,30 € par contrôle) et l'exigence d'une preuve indépendante des performances.

### 3.2 Ce que nous ne recommandons pas, et pourquoi

- **Construire notre propre détecteur (B3)** : il ne reconnaît pas les familles de faux qu'il n'a jamais vues, et sa valeur est négative (−0,28 M€).
- **Déployer directement B1 sans observation** : son score repose sur 2 000 images honnêtes, et sur des familles de faux que les détecteurs ont probablement déjà vues. Un seuil mal réglé sur le trafic réel peut tout faire basculer : à 1 % de clients signalés, B1 passe de +0,42 M€ à −0,09 M€.
- **Ne rien faire** : c'est 1,6 M€ de pertes sur 3 ans, plus un risque réglementaire non chiffré.

### 3.3 Ce qui pourrait nous donner tort

| Hypothèse | Si elle est fausse | Effet sur la recommandation |
|---|---|---|
| Perte de 1 500 € par compte | À 300 €, B1 perd 0,16 M€ | La phase 1 mesure la vraie valeur avant tout investissement lourd |
| 30 % des faux passent le contrôle actuel | À 10 %, B1 perd 0,06 M€ | Idem : à mesurer sur les dossiers revus en phase 1 |
| Les fraudeurs n'utilisent que des familles de faux connues des détecteurs | Les 45 % s'effondrent | Critère n° 2 de la phase 1, et tests trimestriels |

Sur 5 000 scénarios où toutes les hypothèses varient en même temps, B1 est rentable dans **97 %** des cas (gain médian 1,8 M€, intervalle à 90 % de +0,1 à +7,4 M€). Ce calcul ne couvre pas le risque d'un outil de fabrication de visages totalement nouveau : c'est précisément ce que la phase 1 doit tester.

---
## 4. Conformité et éthique

_Analyse établie au 30/11/2026, selon notre lecture des textes à cette date. Elle porte sur le **processus** d'entrée en relation modifié et sur les données **réellement traitées** : le selfie et le score produit par le détecteur. Ce n'est pas un avis juridique._

### 4.1 Cadres applicables

| Cadre | Ce qu'il impose ici | Conséquence pour la recommandation |
|---|---|---|
| **Lutte contre le blanchiment (LCB-FT)** : Code monétaire et financier, art. L.561-5 et suivants ; modalités de vérification à distance aux art. R.561-5-1 et R.561-5-2 | Identifier et vérifier l'identité du client avant l'entrée en relation. À distance, recourir aux mesures listées, dont un prestataire de vérification d'identité à distance (PVID) certifié par l'ANSSI | Le détecteur **complète** le parcours, il ne remplace pas le moyen de vérification reconnu par les textes. Les sources secondaires divergent sur l'article exact qui vise le PVID : à vérifier sur Légifrance avant toute mise en production |
| **ACPR**, rapport sur les comptes rebonds (juillet 2025) | Le superviseur attend une vérification d'identité à distance plus robuste contre les identités usurpées et les pièces falsifiées | Ne rien faire a aussi un **coût réglementaire** : une sanction pour défaut de vigilance. Nous ne l'avons pas chiffré (montant et probabilité inconnus), ce qui rend le coût de l'inaction **sous-estimé** |
| **ANSSI, référentiel PVID** (v1.1 du 01/03/2021 ; nouvelle version en consultation) | Exigences de sécurité pour les prestataires, dont la résistance aux attaques par présentation et par injection | L'option C (acheter à un prestataire certifié) hérite de cette assurance. Notre détecteur interne n'est pas certifié |
| **Orientations EBA** sur l'entrée en relation à distance (EBA/GL/2022/15, applicables depuis le 2 octobre 2023) | Contrôles contre les images falsifiées, détection du vivant, tests réguliers de la solution | Nos tests réguliers par type de faux (protocole « inconnu ») répondent à cette attente de tests. Il faudra les refaire à chaque nouveau générateur |
| **RGPD** | Le selfie est une donnée personnelle. La comparaison de visages dans le KYC est une donnée biométrique (art. 9). Analyse d'impact obligatoire (art. 35 : nouvelle technologie, grande échelle). Pas de décision exclusivement automatisée produisant un effet important sans intervention humaine (art. 22) | **Aucun refus automatique** : un dossier signalé part toujours en revue humaine. Pas de conservation des selfies pour réentraîner le modèle sans base légale et information des clients. AIPD intégrée au coût de conformité |
| **AI Act** (règlement (UE) 2024/1689) | La vérification biométrique 1:1 (« êtes-vous bien la personne que vous prétendez être ? ») est **exclue** des systèmes à haut risque de l'annexe III, point 1 a). La détection de faux visages n'est pas listée en tant que telle. Les obligations de transparence de l'art. 50 visent ceux qui **génèrent** des deepfakes, pas ceux qui les détectent | Selon notre lecture, le détecteur n'est **pas** un système à haut risque. Nous appliquons quand même les bonnes pratiques (documentation, journalisation, contrôle humain), car la classification peut évoluer. Le calendrier d'application de l'AI Act fait l'objet de propositions de report : à revérifier à la date de mise en production |

### 4.2 Personnes touchées

- **Clients honnêtes envoyés en revue à tort**. Au point de fonctionnement retenu, c'est la très grande majorité des dossiers revus (§2). Ils subissent un délai, une démarche de plus, et certains renoncent. **Ce sont eux que la recommandation pénalise.**
- **Groupes potentiellement plus signalés que d'autres** : si le détecteur se trompe plus souvent sur certains visages (couleur de peau, âge, qualité de l'appareil photo), il crée une discrimination indirecte. Notre dataset ne permet pas de le mesurer. **Une condition de mise en production est donc un test d'équité** sur des données représentatives de la clientèle.
- **Personnes dont l'identité est usurpée** : elles sont protégées par la recommandation.
- **Victimes d'escroqueries** dont l'argent transite par des comptes rebonds : elles aussi sont protégées.
- **Analystes de revue** : leur charge augmente. Il faut un dimensionnement et une procédure claire.

### 4.3 Mesures que l'organisation mettrait en place

1. Revue humaine de tout dossier signalé ; jamais de refus automatique (RGPD art. 22).
2. AIPD avant déploiement ; registre de traitement mis à jour ; durée de conservation du score alignée sur celle du dossier KYC.
3. Test d'équité sur un échantillon représentatif avant mise en production, puis chaque trimestre.
4. Tests trimestriels sur de nouveaux types de faux (protocole « inconnu »), avec un seuil d'alerte.
5. Journalisation des scores et des décisions de revue, pour les contrôles de l'ACPR.
6. Information des clients dans la politique de confidentialité.

Ces mesures sont chiffrées dans les postes « conformité ponctuelle » (20 k€) et « conformité annuelle » (10 k€/an) de `params.json`.

---

## 5. Prochaines étapes et suivi

| Quand | Quoi | Qui |
|---|---|---|
| Semaine 1 | Validation de la recommandation et des 4 critères par la direction | Direction fraude et conformité |
| Semaines 1 à 4 | Analyse d'impact RGPD, intégration en mode observation | DPO, équipe data, équipe parcours client |
| Mois 1 à 3 | Observation, revues hebdomadaires, test sur deux outils récents, test d'équité | Équipe data, analystes KYC |
| Fin du mois 3 | Décision de mise en production selon les 4 critères | Direction |

**Indicateurs suivis chaque mois après la mise en production** : part des clients honnêtes signalés, nombre de fraudeurs confirmés parmi les dossiers signalés, pertes sur les comptes ouverts depuis le déploiement, délai moyen de revue, écart de signalement entre groupes de clients.

**Pour régénérer tous les chiffres de ce rapport** : `src/costs.py` (hypothèses dans `params.json`). Le **simulateur** (`/simulateur`) permet de faire varier chaque hypothèse et de voir l'effet sur les trois options.
