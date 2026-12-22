# Guide de soutenance — PoseVision

Ce guide accompagne la présentation `presentation/Soutenance_PoseVision.pptx`. Les notes de présentateur
de chaque diapositive contiennent aussi un texte prêt à l'emploi.

## 1. Pitch de 60 secondes

> « PoseVision est une chaîne d'estimation de pose humaine 2D fondée sur OpenPose BODY_25. Le réseau
> pré-entraîné est exécuté avec OpenCV DNN ; nous avons réimplémenté le décodage des cartes de chaleur
> et des champs PAF, puis construit une évaluation reproductible sur 24 images COCO et une interface
> Streamlit en français. Le prototype obtient un PCK à 10 % de 81,4 % et un OKS moyen de 0,759, avec
> une latence médiane de 0,47 seconde par image sur CPU. Le projet montre aussi les limites du modèle
> et propose une architecture IA & Big Data pour passer à l'échelle. »

## 2. Minutage conseillé (10 à 12 minutes)

| Diapositives | Contenu | Durée |
|---|---|---:|
| 1–2 | Accroche, problème et question directrice | 1 min 15 |
| 3–4 | Objectifs, périmètre et état de l'art | 1 min 30 |
| 5–6 | Architecture BODY_25 et décodage PAF | 2 min 15 |
| 7–8 | Logiciel et démonstration multi-personnes | 1 min 15 |
| 9–10 | Protocole et résultats globaux | 1 min 45 |
| 11–12 | Erreurs, résolution, latence, confiance | 1 min 30 |
| 13–14 | Limites, éthique et architecture cible | 1 min 30 |
| 15–16 | Conclusion, perspectives, questions | 45 s |

## 3. Démonstration en direct

1. Ouvrir un terminal à la racine du projet.
2. Lancer `streamlit run app/streamlit_app.py`.
3. Dans l'onglet **Analyser une image**, choisir l'image « Baseball multi-personnes » et montrer
   les six composantes, puis la personne principale et ses angles.
4. Régler éventuellement la résolution à 256 puis 512 px pour illustrer le compromis avec la latence.
5. Montrer brièvement l'onglet **Résultats & méthode** et un export JSON.

Prévoir une capture ou une vidéo de secours de l'application au cas où le vidéoprojecteur ou le portable
de soutenance ne permettrait pas le lancement.

## 4. Questions fréquentes du jury

**Pourquoi OpenPose plutôt que MediaPipe ?**
OpenPose est bottom-up et illustre complètement les PAF, l'appariement biparti et le groupement
multi-personnes. MediaPipe est plus léger pour le mobile, mais sa topologie et son pipeline sont moins
adaptés à l'étude détaillée des PAF.

**Quelle est la différence entre PCK et OKS ?**
Le PCK est binaire : un point est correct s'il est sous une distance seuil. L'OKS est continu,
pondéré par la surface de la personne et l'incertitude d'annotation. Un OKS moyen élevé peut masquer
des points manquants localement.

**Pourquoi l'échantillon est-il si petit ?**
C'est un choix de projet académique compatible avec une exécution CPU et une revue visuelle complète.
Les intervalles de confiance sont fournis pour ne pas surinterpréter. Une évaluation plus large est la
première perspective.

**Pourquoi le PCK ne progresse-t-il pas toujours avec la résolution ?**
Le PCK utilise une tolérance relative grossière ; une résolution plus élevée améliore surtout la
localisation fine mesurée par l'OKS. Sur huit images, une fluctuation de PCK peut aussi venir d'un
cas particulier.

**Quelle est cette histoire d'ordre des canaux PAF ?**
Le fichier Caffe BODY_25 utilisé n'ordonne pas ses 52 canaux PAF comme la liste de rendu officielle.
Nous avons identifié la permutation en comparant, pour chaque membre, le score d'intégration de tous
les couples de canaux. Le résultat est dans `MODEL_PAF_ORDER` et en annexe A du rapport.

**Quelle est la part de modèle pré-entraîné dans votre travail ?**
Le réseau et les poids sont ceux d'OpenPose, exécutés via OpenCV DNN. Notre travail porte sur le
décodage, la formation des personnes, les indicateurs, l'évaluation, l'interface, les tests et la
documentation. Nous le disons explicitement dans le rapport : nous ne réentraînons pas le modèle.

**Le modèle est-il évalué hors domaine ?**
Non. BODY_25 a été entraîné sur COCO et d'autres corpus. Notre échantillon est issu de COCO val2017 :
c'est une évaluation dans le domaine d'entraînement. Une évaluation sur des vidéos propres au projet
serait nécessaire pour mesurer la généralisation.

**Pourquoi ne pas utiliser un détecteur de personnes ?**
Le protocole évalue la meilleure pose appariée à l'unique personne annotée. Un détecteur serait une
architecture top-down différente et pourrait manquer une personne. Pour une comparaison de détection,
il faudrait compter aussi les faux positifs, ce que notre protocole ne fait pas.

**Comment passer à l'échelle ?**
Séparer collecte, stockage objet, orchestration, workers GPU, service de lecture et supervision.
Kafka et un stockage objet pour l'ingestion, Airflow et des conteneurs pour les lots, Delta/Parquet
pour les résultats, Prometheus/Grafana pour l'observabilité. Les poids doivent être versionnés.

**Quid de la vie privée ?**
La pose est une donnée biométrique au sens large. Il faut une finalité explicite, un consentement
valable, la minimisation, une durée de rétention limitée, un contrôle d'accès et une revue humaine.
Le prototype ne fait ni identification ni diagnostic.

**Quelle est la prochaine amélioration la plus rentable ?**
Convertir le modèle en ONNX/GPU et ajouter un suivi temporel. Cela améliorerait respectivement le débit
et la stabilité des poses sans changer la topologie du projet.

## 5. Points de vigilance avant de présenter

- Remplacer les noms dans `project_config.json`, puis reconstruire le rapport et la soutenance.
- Vérifier que le modèle est présent (`python scripts/download_models.py`) et que Streamlit démarre.
- Ne pas projeter l'onglet de code plus longtemps que nécessaire : montrer `MODEL_PAF_ORDER` et
  `find_peaks` / `_peak_between`.
- Ne pas présenter les seuils de posture comme des normes médicales.
- Annoncer les limites avant que le jury ne les demande : cela renforce la crédibilité du travail.
