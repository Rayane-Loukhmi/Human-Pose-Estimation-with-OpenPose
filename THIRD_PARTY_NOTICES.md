# Avertissements relatifs aux composants tiers

PoseVision est un projet académique non commercial. Le code original de ce dépôt
est distribué sous licence MIT (voir `LICENSE`). Deux composants tiers ont des
conditions distinctes.

## 0. Version 2 — Sujet 9 : MediaPipe Pose et MPII Human Pose

- **MediaPipe Pose (BlazePose)** : framework et modèles de Google AI Edge.
  MediaPipe est distribué sous licence Apache 2.0 ; les modèles pré-entraînés
  Pose sont fournis par Google AI Edge et restent soumis à leurs conditions
  d'utilisation (voir <https://ai.google.dev/edge/mediapipe/solutions/vision/pose_landmarker>).
  Le projet exécute le modèle localement sur CPU, sans service distant.
- **MPII Human Pose Dataset v1.0** : Andriluka, Pishchulin, Gehler et Schiele
  (CVPR 2014), Max Planck Institute for Informatics. Les annotations sont
  librement disponibles pour la recherche ; **l'usage commercial est interdit**
  car les images appartiennent à leurs auteurs d'origine (vidéos YouTube).
  Page officielle :
  <https://www.mpi-inf.mpg.de/departments/computer-vision-and-machine-learning/software-and-datasets/mpii-human-pose-dataset>.
- **Images MPII** : issues du miroir Hugging Face
  <https://huggingface.co/datasets/Voxel51/MPII_Human_Pose_Dataset>, utilisé
  uniquement pour télécharger localement le sous-ensemble sélectionné. Les
  images brutes sont exclues du dépôt Git ; 9 images d'exemple et 3 images de
  la vidéo de démonstration sont conservées à des fins académiques avec leur
  traçabilité dans `data/mpii/manifest.json` et `data/mpii/examples.csv`.
- **Dépendances logicielles** : MediaPipe, OpenCV, scikit-learn, pandas,
  NumPy, Streamlit et leurs dépendances conservent leurs licences respectives.

## 1. Modèle et logiciel OpenPose

- **Auteurs** : Carnegie Mellon University — Perceptual Computing Lab.
- **Dépôt** : <https://github.com/CMU-Perceptual-Computing-Lab/openpose>
- **Licence** : *OpenPose Academic or Non-Profit Organization Noncommercial
  Research Use Only* (texte intégral dans `docs/LICENSE_OpenPose.txt`).
- **Conséquence** : le modèle pré-entraîné BODY_25 et le fichier de définition
  du réseau sont réservés à un usage académique et non commercial. Ils ne
  doivent pas être rediffusés publiquement ni utilisés dans un produit
  commercial sans autorisation de l'université Carnegie Mellon.
- Le script `scripts/download_models.py` télécharge ces fichiers depuis un
  miroir public à des fins de reproduction académique. L'archive de rendu
  `dist/PoseVision_Projet_OpenPose.zip` ne contient pas les poids afin de ne pas
  les redistribuer ; l'utilisateur les télécharge localement.
- L'implémentation Python du décodage (intégration des PAF, appariement glouton,
  composantes connexes, métriques) a été écrite pour ce projet. Le dépôt
  OpenPose a servi de référence pour les constantes BODY_25, l'ordre des paires
  et l'algorithme.

## 2. Images et annotations COCO 2017

- **Jeu de données** : Microsoft COCO — *Common Objects in Context*, split
  `val2017`, annotations `person_keypoints_val2017.json`.
- **Site** : <https://cocodataset.org/#termsofuse>
- **Conditions** : les annotations et le texte de la page COCO sont sous
  CC BY 4.0. Les images sont issues de Flickr et restent soumises à leur licence
  d'origine ; les URL `coco_url` et `flickr_url` sont conservées dans les
  manifestes. Les images ne sont utilisées ici qu'à des fins de recherche
  académique non commerciale, avec attribution.
- Les identifiants et URL figurent dans `data/eval/manifest.json` et
  `data/samples/manifest.json`. Aucune image n'est revendiquée comme créée par
  les auteurs du projet.

## 3. Image de référence OpenCV

`data/samples/opencv_pose.png` provient de `opencv_extra` (fichier
`testdata/dnn/pose.png`), utilisé dans les exemples de démonstration du module
DNN d'OpenCV. Voir <https://github.com/opencv/opencv_extra>.
