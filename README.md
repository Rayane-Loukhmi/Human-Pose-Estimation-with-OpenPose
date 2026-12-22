# PoseVision — Estimation de pose humaine 2D avec OpenPose BODY_25

**Projet d'ingénierie — Vision Artificielle — Filière IA & Big Data (EMSI)**  
Année universitaire 2026–2027

![Aperçu des sorties PoseVision](outputs/figures/teaser.png)

> **En une phrase.** PoseVision transforme une image en squelettes humains structurés (25 points
> BODY_25), puis en indicateurs de posture, avec une évaluation reproductible et une interface
> de démonstration en français.

## Résultats clés

Évaluation sur **24 images COCO val2017** (une personne annotée par image, 342 points, trois strates
de surface), modèle BODY_25 pré-entraîné, entrée 368 px, CPU :

| Indicateur | Valeur | IC 95 % (bootstrap, 5 000 tirages) |
|---|---:|---:|
| PCK @ 0,10 | **81,4 %** | 70,7 % – 90,4 % |
| OKS moyen | **0,759** | 0,661 – 0,840 |
| Images avec OKS ≥ 0,50 | 22 / 24 (91,7 %) | — |
| Points prédits (confiance ≥ 0,1) | 294 / 342 (86,0 %) | — |
| Latence médiane, une image, CPU 368 px | 0,467 s | (p95 : 0,529 s) |

Ces chiffres décrivent un petit échantillon **dans le domaine d'entraînement COCO** : ils ne constituent
pas une comparaison au leaderboard COCO et ne mesurent pas les faux positifs. Les limites sont
discutées dans le rapport.

## Ce que contient le projet

| Livrable | Emplacement |
|---|---|
| Rapport académique (Word + PDF, 35 pages) | [`rapport/Rapport_PoseVision.pdf`](rapport/Rapport_PoseVision.pdf) · [`rapport/Rapport_PoseVision.docx`](rapport/Rapport_PoseVision.docx) |
| Soutenance (PowerPoint + PDF, 16 diapositives, notes incluses) | [`presentation/Soutenance_PoseVision.pdf`](presentation/Soutenance_PoseVision.pdf) · [`presentation/Soutenance_PoseVision.pptx`](presentation/Soutenance_PoseVision.pptx) |
| Moteur OpenPose BODY_25 + décodage PAF | [`src/engine.py`](src/engine.py) · [`src/body25.py`](src/body25.py) |
| Analyse de posture et rendu | [`src/angles.py`](src/angles.py) · [`src/drawing.py`](src/drawing.py) |
| Métriques PCK / OKS / bootstrap | [`src/evaluation.py`](src/evaluation.py) |
| Application Streamlit en français | [`app/streamlit_app.py`](app/streamlit_app.py) |
| Traitement par lot JSONL / CSV | [`src/batch.py`](src/batch.py) |
| Expériences et figures | [`outputs/metrics/`](outputs/metrics/) · [`outputs/figures/`](outputs/figures/) |
| Tests unitaires (9 tests) | [`tests/test_posevision.py`](tests/test_posevision.py) |
| Guide de soutenance et questions du jury | [`docs/GUIDE_SOUTENANCE.md`](docs/GUIDE_SOUTENANCE.md) |
| Archive de livraison | [Release GitHub v1.0.0](https://github.com/Rayane-Loukhmi/Human-Pose-Estimation-with-OpenPose/releases/tag/v1.0.0) (poids exclus, voir licences) |

### Aperçu du rapport et de la soutenance

- Le rapport suit neuf chapitres : introduction, état de l'art, fondements, conception et protocole,
  implémentation, résultats, discussion, architecture IA & Big Data, conclusion, puis références et annexes.
- La soutenance comporte 16 diapositives et **des notes de présentateur en français** pour chaque slide.
- Les chapitres 6 et 7 distinguent explicitement ce que les chiffres permettent d'affirmer et ce qu'ils
  ne permettent pas de conclure.

## Démarrage rapide

Prérequis : Python 3.11 ou plus récent (testé avec Python 3.14 sous Windows 11), environ 500 Mo d'espace
libre pour le modèle et les dépendances.

```powershell
python -m pip install -r requirements.txt
python scripts/download_models.py          # télécharge et vérifie le modèle BODY_25 (~105 Mo)
streamlit run app/streamlit_app.py
```

L'application s'ouvre dans le navigateur (par défaut <http://localhost:8501>). Le dossier `data/` livré
contient déjà les images de démonstration et l'échantillon COCO ; les annotations sont aussi incluses.

> Les poids OpenPose sont soumis à une licence **académique, non commerciale**. Ils ne sont pas
> versionnés dans le dépôt Git ni inclus dans l'archive de livraison ; le script
> `download_models.py` les télécharge localement après vérification SHA-256.

### Commandes utiles

```powershell
# Tests unitaires
python -m unittest discover -s tests -v

# Rejouer toute l'évaluation, l'étude de résolution et la latence
python scripts/run_experiments.py

# Régénérer les images annotées et la galerie
python scripts/build_gallery.py

# Régénérer les figures du rapport
python scripts/make_figures.py

# Reconstruire le rapport et la présentation
python scripts/build_report.py
python scripts/build_slides.py

# Traiter un dossier d'images par lot
python -m src.batch --input data/samples/gallery --output outputs/batch_demo --annotated-dir outputs/examples/batch
```

La génération complète du PDF du rapport est en deux passes (la table des matières est paginée à partir
du PDF réel) :

```powershell
python scripts/build_report.py
# convertir rapport/Rapport_PoseVision.docx en PDF (Word ou LibreOffice) vers rapport/Rapport_PoseVision.pdf
python scripts/resolve_pdf_pages.py --pdf rapport/Rapport_PoseVision.pdf
python scripts/build_report.py --pages outputs/report_pages.json
# reconvertir le DOCX final en PDF
```

## Ce que fait le moteur

Le projet n'installe pas la bibliothèque C++ OpenPose complète. Il exécute **le modèle Caffe officiel
BODY_25 avec le module DNN d'OpenCV** et réimplémente en Python le décodage :

1. le réseau produit **78 canaux** : 25 cartes de chaleur utiles, 1 canal auxiliaire et 52 canaux PAF
   (26 membres × 2 composantes) ;
2. les maxima locaux de chaque carte donnent les points candidats (seuil 0,10 ; jusqu'à 64 par point,
   raffinement sous-pixellaire 5 × 5) ;
3. chaque paire de candidats est scorée par la moyenne du produit scalaire entre le champ PAF et la
   direction du segment, sur dix échantillons ;
4. un appariement biparti glouton accepte les meilleurs scores (seuil 0,05) sans réutiliser un candidat ;
5. les composantes connexes d'au moins trois points forment les personnes.

**Point technique important.** Dans le fichier Caffe BODY_25 utilisé, l'ordre des canaux PAF ne suit pas
l'ordre de la liste de rendu officielle. La permutation correcte est codée dans `MODEL_PAF_ORDER`
(`src/body25.py`) et documentée dans l'annexe A du rapport. L'utiliser directement conduit à des
squelettes incomplets.

Le modèle BODY_25 comporte 25 points : nez, cou, épaules, coudes, poignets, bassin, hanches, genoux,
chevilles, yeux, oreilles, orteils et talons. Le fichier `pose_deploy.prototxt` fourni comporte quatre
étages de raffinement.

## Interface et indicateurs

L'application Streamlit comprend quatre onglets :

- **Analyser une image** : image de démonstration ou téléversement, réglage de la résolution et des seuils,
  image annotée, sélection de la personne, angles articulaires, inclinaisons, table des 25 points,
  export JSON et image ;
- **Galerie multi-personnes** : scènes à 2, 3 et 6 composantes ;
- **Résultats & méthode** : métriques, intervalles de confiance, figures et données détaillées ;
- **Comprendre OpenPose** : quatre idées clés et légende des couleurs.

Les indicateurs de posture sont des **heuristiques de lecture** (tronc : 10°/20° ; épaules : 5°/12° ;
décalage épaules-hanches : 15 %/35 %). Ils ne sont ni cliniquement validés ni destinés à un diagnostic.
La confiance affichée est un score interne non calibré ; elle sert à trier les cas, pas à décider seule.

## Protocole d'évaluation

- **Données** : COCO val2017, annotation `person_keypoints_val2017.json`, exactement une annotation
  personne non-`crowd` par image, au moins 12 points annotés, petite dimension ≥ 480 px.
- **Échantillon** : 24 images, huit par strate de surface relative de la boîte : grande (≥ 30 %),
  moyenne (12–30 %), petite (4–12 %). Sélection par hachage SHA-256, sans choix d'après le résultat.
- **Vérité terrain** : les 17 points COCO ; les points BODY_25 propres au bassin et aux pieds ne sont pas
  évalués quantitativement.
- **Appariement** : pour chaque image, la prédiction retenue est celle de meilleur OKS avec l'unique
  personne annotée. Le protocole ne mesure donc pas les faux positifs.
- **Métriques** : PCK @ 0,05 / 0,10 / 0,20 (distance ≤ α × diagonale de la boîte, point manquant = échec) ;
  OKS avec les sigmas COCO ; taux d'images avec OKS ≥ 0,50 ; taux de présence ; erreur normalisée.
- **Incertitude** : bootstrap percentile au niveau image, 5 000 tirages, IC 95 %.

Le modèle ayant été entraîné sur COCO (entre autres), il s'agit d'une évaluation **dans le domaine
d'entraînement**. Avec 24 images, les intervalles sont larges et les comparaisons entre strates restent
des observations, pas des effets causaux.

### Où le modèle se trompe

| Point clé | PCK @ 0,10 | Lecture |
|---|---:|---|
| Œil gauche | 100,0 % | parmi les plus fiables |
| Épaule gauche / droite | 91,7 % | bon ancrage du haut du corps |
| Hanches gauche / droite | 66,7 % | souvent ambiguës ou occultées |
| Genou gauche | 63,2 % | sensible à l'échelle et au groupement |
| Cheville gauche | 58,8 % | point le plus fragile de l'échantillon |

Les échecs qualitatifs sont documentés dans le rapport : contre-jour extrême (aucune détection), personne
presque entièrement masquée par un drap, fragments de spectateurs sur une image de baseball, faux positifs
sur une vitrine. Voir `outputs/figures/qualitatif_4.png` et `outputs/figures/pck_par_point.png`.

## Structure du dépôt

```text
Projet/
├── README.md                       ce fichier
├── project_config.json             titre, auteurs, enseignant, établissement (à personnaliser)
├── requirements.txt
├── LICENSE                         licence MIT du code original
├── THIRD_PARTY_NOTICES.md          licences OpenPose / COCO / OpenCV
├── src/                            moteur, topologie, angles, dessin, évaluation, lot
├── app/streamlit_app.py            interface interactive
├── scripts/                        préparation des données, expériences, figures, documents
├── tests/test_posevision.py        9 tests unitaires
├── data/                           images de démonstration, échantillon COCO, manifestes
├── models/                         README + téléchargement du modèle (poids non versionnés)
├── outputs/
│   ├── metrics/                    métriques JSON/CSV et résultats de résolution / latence
│   ├── figures/                    figures du rapport et de la soutenance
│   ├── examples/                   images annotées et galerie
│   └── batch_demo.*                exemple de traitement par lot
├── rapport/                        Rapport_PoseVision.docx et .pdf
├── presentation/                   Soutenance_PoseVision.pptx et .pdf
└── docs/                           licence OpenPose, sources de référence
```

L'archive `dist/PoseVision_Projet_OpenPose.zip` est générée localement par
`python scripts/package_delivery.py` ; elle est publiée dans les Releases GitHub et n'est pas suivie par Git.

## Personnaliser la page de garde

Les noms, l'enseignant et l'e-mail sont des espaces réservés dans [`project_config.json`](project_config.json).
Modifiez ce fichier, puis relancez :

```powershell
python scripts/build_report.py
python scripts/build_slides.py
```

La pagination du rapport peut être rafraîchie avec les deux passes décrites plus haut si le volume de
texte change. La soutenance et le rapport reprennent automatiquement les champs du fichier de configuration.

## Limites et éthique

- **Techniques** : occultations, contre-jour, petites personnes, ambiguïtés de groupement, absence de
  suivi temporel, pas de profondeur ni de 3D, optimalité non garantie de l'appariement glouton.
- **Données** : 24 images, équilibre démographique non mesuré, évaluation dans le domaine COCO.
- **Usage** : outil d'aide à la lecture, jamais diagnostic médical. Toute captation réelle exige information,
  consentement, minimisation, durée de rétention limitée et contrôle d'accès (RGPD, NIST AI RMF).
- Le prototype traite les images localement et n'appelle aucun service distant. Ne téléversez pas de
  données personnelles sensibles dans l'interface de démonstration.

## Licence et attribution

- Le code original de PoseVision est sous licence **MIT** (`LICENSE`).
- Le modèle et le logiciel **OpenPose** sont soumis à la licence académique non commerciale de Carnegie
  Mellon University (`docs/LICENSE_OpenPose.txt`) ; les poids ne sont pas inclus dans l'archive de livraison.
- Les images et annotations **COCO 2017** sont créditées dans les manifestes et `data/README.md` ; les
  images restent soumises à leur licence Flickr d'origine.
- L'image de référence OpenCV provient de `opencv_extra`.

Voir [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) pour le détail.

## Références principales

1. Cao, Z., Simon, T., Wei, S.-E. et Sheikh, Y. (2017). *Realtime Multi-Person 2D Pose Estimation using
   Part Affinity Fields*. CVPR. DOI : 10.1109/CVPR.2017.143.
2. Cao, Z., Hidalgo, G., Simon, T., Wei, S.-E. et Sheikh, Y. (2021). *OpenPose: Realtime Multi-Person
   2D Pose Estimation Using Part Affinity Fields*. IEEE TPAMI, 43(1), 172–186.
3. Lin, T.-Y. et al. (2014). *Microsoft COCO: Common Objects in Context*. ECCV.
4. La bibliographie complète (23 références) est dans le rapport, chapitre « Références bibliographiques ».

---

**PoseVision** · Projet académique non commercial · EMSI · Filière IA & Big Data · 2026–2027
