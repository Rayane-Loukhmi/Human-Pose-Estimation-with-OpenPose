# PoseVision Posture — Sujet 9

**Human Pose Estimation with OpenPose (Image / Vidéo)**  
**Prétraitement vidéo → MediaPipe Pose 33 points 3D → KNN / SVM → reconnaissance de posture en temps réel**

Projet d'ingénierie — **Vision Artificielle** — Filière **IA & Big Data** — EMSI — 2026–2027

![Exemple de reconnaissance de posture](outputs/examples/posture_bras_leves.jpg)

> Cette version 2 suit le **sujet 9** : MediaPipe Pose (BlazePose) extrait 33 points 3D sur CPU, un filtre
> One Euro stabilise les coordonnées, puis un classifieur **KNN ou SVM** entraîné sur **MPII Human Pose**
> reconnaît la posture **Debout**, **Assis** ou **Bras levés**, en image, vidéo ou webcam. La version 1
> OpenPose BODY_25 reste disponible comme complément méthodologique.

## Résultats clés

| Indicateur | Résultat |
|---|---:|
| Accuracy SVM RBF (test tenu à l'écart) | **73,1 %** — IC 95 % : 62,8–82,0 % |
| F1 macro SVM | **71,8 %** |
| Accuracy KNN (k = 9, distance) | 66,7 % — F1 macro 66,2 % |
| Baseline majoritaire | 28,2 % |
| Images MPII sélectionnées | 450 (360 train / 90 test), 3 classes équilibrées |
| Poses MediaPipe exploitables | 413 / 450 (91,8 %) |
| Latence médiane MediaPipe, CPU | 40,5 ms par image |
| Réduction du sautillement par One Euro | **−76,5 %** sur une séquence MPII perturbée |
| Changements de classe sur la séquence test | 2 → 0 |
| Débit vidéo de démonstration, CPU | ≈ 33 images/s (MediaPipe + One Euro + SVM) |

Le SVM est retenu comme modèle par défaut ; le KNN reste sélectionnable dans l'application.

## Les quatre phases du sujet, réalisées

1. **Prétraitement** — normalisation de la résolution (≤ 960 × 720), filtre One Euro sur les 99 coordonnées,
   vote majoritaire glissant sur sept prédictions (`src/pose_mediapipe.py`, `src/temporal_filter.py`, `src/realtime.py`).
2. **Extraction de caractéristiques** — 33 points MediaPipe Pose en 3D sur CPU (coordonnées image et monde,
   visibilité), puis normalisation par le bassin et la longueur du tronc → 99 features (`src/posture_features.py`).
3. **Apprentissage** — KNN et SVM RBF comparés par validation croisée `StratifiedGroupKFold(5)` groupée par vidéo,
   réglage des hyperparamètres, évaluation unique sur 78 images de test issues de 43 vidéos jamais vues
   (`scripts/train_posture_classifier.py`).
4. **Reconnaissance** — webcam temps réel via OpenCV (`scripts/webcam_demo.py`) et interface Streamlit en français
   (`app/posture_app.py`) : image, photo webcam, vidéo ou exemple MPII.

## Livrables

| Livrable | Emplacement |
|---|---|
| **Rapport de projet (25 pages, Word + PDF)** | [`rapport/Rapport_Sujet9_Posture.pdf`](rapport/Rapport_Sujet9_Posture.pdf) · [`.docx`](rapport/Rapport_Sujet9_Posture.docx) |
| **Soutenance Sujet 9 (15 diapositives, notes incluses)** | [`presentation/Soutenance_Sujet9_Posture.pptx`](presentation/Soutenance_Sujet9_Posture.pptx) · [`.pdf`](presentation/Soutenance_Sujet9_Posture.pdf) |
| **Glossaire technique (116 termes, 11 pages, PDF + Word)** | [`docs/Glossaire_Technique_Soutenance_15slides.pdf`](docs/Glossaire_Technique_Soutenance_15slides.pdf) · [`.docx`](docs/Glossaire_Technique_Soutenance_15slides.docx) · [`.md`](docs/Glossaire_Technique_Soutenance_15slides.md) |
| **Guide pédagogique de la plateforme Streamlit (16 pages, PDF + Word)** | [`docs/Comprendre_Plateforme_Streamlit_PoseVision.pdf`](docs/Comprendre_Plateforme_Streamlit_PoseVision.pdf) · [`.docx`](docs/Comprendre_Plateforme_Streamlit_PoseVision.docx) |
| Archive complète | [Release GitHub v2.4.0](https://github.com/Rayane-Loukhmi/Human-Pose-Estimation-with-OpenPose/releases/tag/v2.4.0) |
| Application Sujet 9 | [`app/posture_app.py`](app/posture_app.py) |
| Script webcam | [`scripts/webcam_demo.py`](scripts/webcam_demo.py) · [`src/realtime.py`](src/realtime.py) |
| Données et métriques | [`data/mpii/manifest.json`](data/mpii/manifest.json) · [`data/mpii/processed/`](data/mpii/processed/) · [`outputs/posture/`](outputs/posture/) |
| Modèles entraînés | [`models/posture_classifier.json`](models/posture_classifier.json) · `models/posture_svm.joblib` · `models/posture_knn.joblib` |
| Tests | [`tests/`](tests/) — 16 tests (9 OpenPose + 7 Sujet 9) |
| Rapport v1 OpenPose BODY_25 (complément) | [`rapport/Rapport_PoseVision.pdf`](rapport/Rapport_PoseVision.pdf) |
| Guide de soutenance v1 (méthode) | [`docs/GUIDE_SOUTENANCE.md`](docs/GUIDE_SOUTENANCE.md) |
| **Guide d'utilisation pas à pas** | [`docs/GUIDE_UTILISATION.md`](docs/GUIDE_UTILISATION.md) |

## Démarrage rapide

**Python 3.12 est recommandé** (MediaPipe 0.10.21 teste cette version ; Python 3.14 n'est pas supporté par MediaPipe 0.10).
Les modèles entraînés, les features et les images de démonstration sont déjà dans le dépôt : aucune donnée
brute supplémentaire n'est nécessaire pour lancer l'application.

```powershell
py -3.12 -m pip install -r requirements-sujet9.txt
py -3.12 -m streamlit run app/posture_app.py
```

Reconnaissance **webcam temps réel** (fenêtre OpenCV, `q` pour quitter) :

```powershell
py -3.12 scripts/webcam_demo.py
py -3.12 scripts/webcam_demo.py --model knn
py -3.12 scripts/webcam_demo.py --source outputs/videos/demo_posture.mp4
```

> Sans webcam, `--source` accepte n'importe quelle vidéo. `--no-display` désactive la fenêtre et
> `--output chemin.mp4` enregistre la vidéo annotée. La webcam de Streamlit permet une photo ; le script
> OpenCV assure le flux continu et l'affichage des FPS.

### Vidéos de test fournies

| Vidéo | Description |
|---|---|
| [`outputs/videos/demo_posture.mp4`](outputs/videos/demo_posture.mp4) | Vidéo source de démonstration : 3 images MPII (debout, assis, bras levés), 72 trames, 20 images/s, 3,6 s, 640 × 480. |
| [`outputs/videos/demo_posture_annote.mp4`](outputs/videos/demo_posture_annote.mp4) | Même séquence traitée par `webcam_demo.py` : squelette MediaPipe, posture SVM lissée par One Euro et vote majoritaire, FPS affichés. |
| [`outputs/videos/demo_posture_apercu.jpg`](outputs/videos/demo_posture_apercu.jpg) | Planche d'aperçu de la vidéo source (7 trames extraites). |
| [`outputs/videos/demo_posture_annote_apercu.jpg`](outputs/videos/demo_posture_annote_apercu.jpg) | Planche d'aperçu de la vidéo annotée. |

Pour régénérer la vidéo annotée :

```powershell
py -3.12 scripts/webcam_demo.py --source outputs/videos/demo_posture.mp4 --output outputs/videos/demo_posture_annote.mp4 --no-display
```

## Reproduire les données et l'entraînement

Les **images MPII brutes ne sont pas versionnées** (taille et droits des images) ; elles sont restaurées
par le script de préparation. Les modèles livrés permettent d'utiliser l'application sans refaire cette étape.

```powershell
py -3.12 scripts/prepare_mpii_subset.py       # annotations MPI + 450 images via miroir HF
py -3.12 scripts/extract_posture_features.py  # 33 points MediaPipe + features
py -3.12 scripts/train_posture_classifier.py  # KNN, SVM, métriques, modèles
py -3.12 scripts/evaluate_temporal_filter.py  # One Euro sur séquence MPII perturbée
py -3.12 scripts/make_posture_figures.py      # figures, exemple, vidéo de démonstration
py -3.12 -m unittest discover -s tests -v     # 16 tests
```

Pour régénérer le rapport et la soutenance Sujet 9 (Word/PowerPoint) : `python scripts/build_report_subject9.py`
et `python scripts/build_slides_subject9.py`, puis résoudre la pagination du rapport avec
`scripts/resolve_pdf_pages.py` (voir l'aide du script).

### Source MPII et traçabilité

- **Dataset** : MPII Human Pose Dataset v1.0 — <https://www.mpi-inf.mpg.de/departments/computer-vision-and-machine-learning/software-and-datasets/mpii-human-pose-dataset>
- **Annotations** : archive officielle MPI `mpii_human_pose_v1_u12_2.zip` et annotations MMPose `mpii_annotations.tar`.
- **Images** : miroir Hugging Face [`Voxel51/MPII_Human_Pose_Dataset`](https://huggingface.co/datasets/Voxel51/MPII_Human_Pose_Dataset).
- **Licence** : annotations disponibles pour la recherche, usage commercial interdit (images appartenant à leurs auteurs d'origine).
- **Sélection** : hachage SHA-256 déterministe ; vidéos sources disjointes entre train et test ; au plus 4 images par vidéo et par classe ; 120 images d'entraînement et 30 de test par classe avant extraction.

### Définition des classes

| Classe | Définition |
|---|---|
| **Debout** | Activité MPII contenant « standing ». |
| **Assis** | Activité MPII contenant « sitting ». |
| **Bras levés** | Hors activités sitting/standing, les deux poignets annotés sont visibles et au-dessus des épaules et du cou (règle géométrique). |

Les étiquettes ne sont pas une vérité clinique : ce sont des définitions opérationnelles, discutées dans le rapport.
La confusion principale du SVM est **assis / debout** (rappel assis 54,5 %, debout 75,0 %, bras levés 85,7 %) ;
les bras levés sont mieux séparés. Les features sans repère de sol et les étiquettes d'activité MPII expliquent
une partie de ces erreurs.

## Ce que contient le dépôt

```text
src/
  pose_mediapipe.py        MediaPipe Pose 33 points 3D (CPU) + dessin
  posture_features.py      normalisation bassin/tronc, 99 features, indicateurs
  temporal_filter.py       One Euro, FeatureSmoother, vote majoritaire
  posture_model.py         chargement des classifieurs KNN/SVM
  realtime.py              session vidéo/webcam complète
  engine.py, batch.py...   moteur OpenPose BODY_25 de la version 1 (conservé)
app/
  posture_app.py           interface Streamlit du Sujet 9 (4 onglets)
  streamlit_app.py         démonstrateur OpenPose BODY_25 (version 1)
scripts/
  prepare_mpii_subset.py   téléchargement MPII + sélection 450 images
  extract_posture_features.py
  train_posture_classifier.py
  evaluate_temporal_filter.py
  make_posture_figures.py
  webcam_demo.py
  build_report_subject9.py, build_slides_subject9.py
data/mpii/
  manifest.json            sélection, sources, compteurs, classes
  examples/ + examples.csv 9 images de démonstration (3 par classe)
  processed/               landmarks_33.csv (413 poses) + features.csv (99 features)
models/
  posture_classifier.json  métadonnées, mapping classes et scores
  posture_svm.joblib, posture_knn.joblib, posture_baseline.joblib
outputs/posture/           métriques, matrices, PCA, lissage, démo vidéo
outputs/examples/          exemple posture Bras levés, images OpenPose v1
outputs/videos/            demo_posture.mp4
rapport/                   Rapport_Sujet9_Posture.* + Rapport_PoseVision.* (v1)
presentation/              Soutenance_Sujet9_Posture.* + Soutenance_PoseVision.* (v1)
tests/                     16 tests unitaires
```

## Modèle, reproductibilité et limites

- **Pipeline** : `StandardScaler → PCA(95 %) → KNN/SVM RBF`. La PCA et le scaler sont ajustés dans chaque pli ;
  le test n'est jamais utilisé pour le réglage.
- **Validation** : `StratifiedGroupKFold(5)` avec les vidéos comme groupes ; test final de 78 images issues
  de 43 vidéos jamais vues.
- **Seeds** : `random_state=42` ; sélection des images par SHA-256.
- **Lissage** : One Euro (`f_min = 1,0 Hz`, `β = 0,35`) sur les 99 coordonnées + vote majoritaire sur 7 prédictions.
  L'évaluation temporelle utilise une séquence MPII perturbée synthétiquement (translation, rotation, échelle, bruit) ;
  elle démontre le filtre mais ne remplace pas une évaluation sur vidéos réelles annotées.
- **Limites** : 78 images de test, étiquettes issues d'activités MPII, classe « bras levés » par règle géométrique,
  confusion assis/debout, pas de repère de sol, performance non mesurée sur webcam réelle, biais démographiques non mesurés.
- **Éthique** : reconnaissance de posture = donnée biométrique au sens large. Consentement, information, minimisation,
  durée de conservation limitée et revue humaine. Jamais un diagnostic médical.

## Place d'OpenPose et de MediaPipe

- **OpenPose BODY_25 (version 1)** : moteur bottom-up, 25 points, décodage PAF, évaluation PCK/OKS, rapport de 35 pages
  et interface `app/streamlit_app.py`. Il reste dans le dépôt comme référence méthodologique et baseline.
- **MediaPipe Pose (version 2, Sujet 9)** : moteur d'extraction des 33 points 3D utilisé pour les features du classifieur.
  Les poids OpenPose sont exclus du dépôt et téléchargés par `scripts/download_models.py` (licence académique non commerciale).

## Licences

- Code original PoseVision : **MIT** (`LICENSE`).
- **MediaPipe** : Apache 2.0 ; les modèles Pose associés sont distribués par Google AI Edge (voir leur fiche de licence).
- **MPII Human Pose** : annotations pour la recherche, usage commercial interdit ; images © leurs auteurs respectifs.
- **OpenPose BODY_25** : licence académique non commerciale de Carnegie Mellon University (`docs/LICENSE_OpenPose.txt`).
- Détail dans [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) et [`data/README.md`](data/README.md).

## Références principales

1. Andriluka, M., Pishchulin, L., Gehler, P. et Schiele, B. (2014). *2D Human Pose Estimation: New Benchmark and State of the Art Analysis*. CVPR.
2. Bazarevsky, V. et al. (2020). *BlazePose: On-device Real-time Body Pose Tracking*. arXiv:2006.10204.
3. Lugaresi, C. et al. (2019). *MediaPipe: A Framework for Building Perception Pipelines*. arXiv:1906.08172.
4. Cao, Z. et al. (2021). *OpenPose: Realtime Multi-Person 2D Pose Estimation Using Part Affinity Fields*. IEEE TPAMI.
5. Casiez, G., Roussel, N. et Vogel, D. (2012). *1€ Filter: A Simple Speed-based Low-pass Filter for Noisy Input in Interactive Systems*. CHI.

La bibliographie complète (10 références) figure dans le rapport Sujet 9.

---

**PoseVision Posture** · Sujet 9 · MediaPipe Pose 33 points 3D · KNN / SVM · MPII · webcam temps réel · EMSI 2026–2027
