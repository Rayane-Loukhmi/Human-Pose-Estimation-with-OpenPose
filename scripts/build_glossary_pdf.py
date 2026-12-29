"""Construit le glossaire technique de la soutenance Sujet 9 (Markdown + DOCX).

Le PDF est produit ensuite par conversion du DOCX (Word/LibreOffice) :
    python scripts/build_glossary_pdf.py
    # convertir docs/Glossaire_Technique_Soutenance_15slides.docx en PDF
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_ROW_HEIGHT_RULE, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from build_report import (  # noqa: E402
    CORAL, GRID, INK, MUTED, PALE_PEACH, PALE_SAND, PALE_TEAL, TEXT_WIDTH_CM,
    Report, add_bottom_border, add_page_field, add_rich, configure_styles,
    fr, rgb, set_cell_border, set_cell_margins, set_cell_width, set_paragraph_spacing,
    set_repeat_table_header, set_row_cant_split, set_run_font, set_table_borders, shade_cell,
)

CFG = json.loads((ROOT / "project_config.json").read_text(encoding="utf-8"))
DOCS = ROOT / "docs"
DOCX_PATH = DOCS / "Glossaire_Technique_Soutenance_15slides.docx"
MD_PATH = DOCS / "Glossaire_Technique_Soutenance_15slides.md"
PDF_PATH = DOCS / "Glossaire_Technique_Soutenance_15slides.pdf"


def T(term: str, definition: str, slides: str) -> dict[str, str]:
    return {"term": term, "definition": definition, "slides": slides}


SECTIONS: list[dict[str, Any]] = [
    {
        "title": "1. Pose, modèles de vision et temps réel",
        "intro": "Les notions qui permettent de comprendre ce que le système observe, quels outils il utilise et comment il produit une réponse en temps réel.",
        "terms": [
            T("Estimation de pose humaine (Human Pose Estimation)", "Localiser dans une image ou une vidéo des points anatomiques (articulations, visage, mains, pieds) et les organiser en squelette. Ici, la pose est l'étape intermédiaire avant la classification de posture.", "D1–D2, D6"),
            T("Point clé / landmark", "Position caractéristique du corps (épaule, genou, etc.), généralement décrite par (x, y) et une confiance. MediaPipe ajoute z, la visibilité et la présence.", "D2, D6"),
            T("Squelette", "Représentation graphique d'une pose : les points clés sont les nœuds, les segments entre points sont les arêtes.", "D2, D12"),
            T("Pose 2D", "Coordonnées des points dans le plan de l'image. C'est le format produit par OpenPose BODY_25 dans la version 1.", "D3"),
            T("Pose 3D", "Coordonnées x, y et z d'un point. MediaPipe fournit des points « image » avec un z relatif et des points « monde » en 3D ; la profondeur reste une estimation.", "D1, D6"),
            T("OpenPose", "Bibliothèque et méthode d'estimation de pose multi-personnes (CMU) fondée sur des cartes de chaleur et des champs PAF. Elle reste la référence méthodologique et la baseline de la version 1.", "D1–D3, D13"),
            T("BODY_25", "Topologie OpenPose à 25 points 2D (dont le bassin et les pieds) et 26 membres. Sortie 2D, utilisée comme référence et non pour les features du classifieur.", "D2–D3, D13"),
            T("Part Affinity Fields (PAF)", "Champs vectoriels 2D prédits le long des membres pour relier les points candidats d'une même personne (OpenPose).", "D3"),
            T("Bottom-up", "Stratégie qui détecte tous les points puis les regroupe en personnes, par opposition au top-down (détecter chaque personne puis l'estimer). OpenPose est bottom-up.", "D3 (notion associée)"),
            T("Caffe", "Framework d'apprentissage profond d'origine. Les poids OpenPose BODY_25 sont des fichiers Caffe (.caffemodel / .prototxt), chargés par OpenCV DNN dans la version 1.", "D3"),
            T("Multi-personnes", "Capacité à traiter plusieurs personnes dans une même image. OpenPose le fait en une passe réseau, avec un groupement ultérieur des points.", "D3"),
            T("Baseline", "Référence simple à laquelle comparer un modèle. Ici : OpenPose BODY_25 comme baseline méthodologique de la v1 et la classe majoritaire comme baseline de classification.", "D3, D9"),
            T("MediaPipe", "Framework de pipelines de perception de Google (vision, audio, etc.) exécutables localement, sur CPU ou mobile.", "D2, D6"),
            T("MediaPipe Pose (BlazePose)", "Solution de MediaPipe fondée sur l'architecture BlazePose : elle retourne 33 points clés 3D par personne et fonctionne ici sur CPU.", "D1–D2, D6"),
            T("BlazePose", "Architecture légère de détection et d'estimation de pose utilisée par MediaPipe Pose ; elle combine détection de la personne et régression des points.", "D2–D3, D6"),
            T("model_complexity=1", "Paramètre de MediaPipe qui choisit la capacité du modèle Pose (0 = Lite, 1 = Full, 2 = Heavy selon la version). Le réglage 1 est utilisé ici, sans GPU.", "D6"),
            T("Coordonnées image", "Coordonnées normalisées dans l'image : x et y dans [0, 1], z relatif. Elles sont faciles à superposer sur l'image mais dépendent du cadrage et de la résolution.", "D6"),
            T("Coordonnées monde", "Coordonnées 3D exprimées en mètres dans un repère centré sur le bassin, indépendantes de la position dans l'image. Ce sont les 99 features du classifieur.", "D3, D6"),
            T("Visibilité", "Score dans [0, 1] indiquant si un point est visible dans l'image. Il est utilisé pour l'affichage et le contrôle qualité.", "D6"),
            T("Présence", "Score dans [0, 1] indiquant si le point est présent dans le cadre, même partiellement hors champ. C'est une sortie de MediaPipe.", "D6"),
            T("Confiance", "Score associé à une prédiction (classe de posture, visibilité). La confiance de classe du SVM n'est pas calibrée : elle sert à trier les cas, pas à garantir la justesse.", "D1, D6, D14"),
            T("Inférence", "Exécution d'un modèle déjà entraîné sur de nouvelles données, par opposition à l'entraînement. L'inférence SVM prend moins d'une milliseconde ; l'extraction MediaPipe environ 41 ms.", "D7, D12"),
            T("CPU / GPU", "Processeur central / processeur graphique. Tout le projet tourne sur CPU, sans GPU, pour rester portable et reproductible.", "D1–D3, D6, D12"),
            T("API Python", "Interface de programmation en Python. Ici, l'appel `mediapipe.solutions.pose.Pose` encapsule le modèle d'extraction.", "D3, D6"),
            T("OpenCV", "Bibliothèque de vision par ordinateur utilisée pour lire images et vidéos, accéder à la webcam, dessiner le squelette et afficher la fenêtre temps réel.", "D2, D12–D13"),
            T("Streamlit", "Framework Python qui transforme un script en application web interactive ; utilisé pour `app/posture_app.py`.", "D2, D12–D13"),
            T("Webcam", "Caméra reliée à l'ordinateur. Elle sert soit à prendre une photo dans Streamlit, soit à un flux continu via `scripts/webcam_demo.py`.", "D1–D2, D12"),
            T("Temps réel", "Traitement dont la latence est assez faible pour un retour interactif. Ici environ 33 images/s sur la vidéo de démonstration ; ce n'est pas une garantie de temps réel strict.", "D1–D2, D12"),
            T("FPS / images par seconde", "Débit de trames traitées par seconde ; mesure de fluidité (environ 33 images/s, soit 33 FPS).", "D12"),
            T("Latence", "Temps nécessaire pour produire une sortie : extraction MediaPipe médiane 40,5 ms, SVM moins de 1 ms. À ne pas confondre avec le débit (FPS).", "D6–D7, D12"),
            T("Trame (frame)", "Image unique d'une vidéo. La séquence d'évaluation temporelle comporte 60 trames.", "D5, D12"),
            T("Mode suivi", "Mode vidéo de MediaPipe où les points de la trame précédente aident la trame suivante (`static_image_mode=False`), ce qui réduit les changements brutaux.", "D12"),
        ],
    },
    {
        "title": "2. Données, protocole et évaluation",
        "intro": "Les termes liés à MPII, à la séparation des données et aux métriques qui justifient le choix du modèle.",
        "terms": [
            T("MPII Human Pose", "Jeu de données de référence (Max Planck Institute, CVPR 2014) : environ 25 000 images, 16 points de pose et une activité par image.", "D4"),
            T("Jeu de données (dataset)", "Ensemble structuré d'images et d'annotations utilisé pour l'entraînement et l'évaluation.", "D4"),
            T("Annotation", "Information de référence produite par un humain (points, classe, visibilité). MPII fournit les activités et les points 2D.", "D4, D14"),
            T("Classe / étiquette", "Catégorie cible d'un problème de classification : ici Debout, Assis ou Bras levés.", "D2, D4"),
            T("Activité MPII (standing / sitting)", "Libellé d'activité associé à l'image. « standing » définit la classe Debout et « sitting » la classe Assis.", "D4, D10"),
            T("Règle géométrique « Bras levés »", "Définition opérationnelle : les deux poignets annotés sont visibles et situés au-dessus des épaules et du cou. Ce n'est pas une activité officielle MPII.", "D4, D14"),
            T("Jeu d'entraînement / jeu de test", "Parties distinctes des données : le train sert à apprendre, le test à évaluer une seule fois. Il y a 335 images dans le train et 78 dans le test après extraction.", "D4, D8–D9"),
            T("Validation", "Sous-ensemble ou protocole qui sert à choisir les hyperparamètres et à estimer la performance sans toucher au test.", "D8"),
            T("Fuite de données (data leakage)", "Situation où une information du test ou de la validation influence l'entraînement ou le choix des features, ce qui gonfle artificiellement les scores.", "D8, D13"),
            T("Groupes = vidéos", "Toutes les images d'une même vidéo source sont traitées comme un groupe indivisible : elles ne peuvent pas être réparties entre train et test.", "D4, D8"),
            T("Validation croisée (cross-validation)", "Découpage répété du train en plusieurs plis pour évaluer un modèle et régler ses hyperparamètres.", "D8"),
            T("Pli (fold)", "Une des découpes de la validation croisée. Ici, cinq plis.", "D8, D13"),
            T("StratifiedGroupKFold(5)", "Variante de validation croisée de scikit-learn qui respecte à la fois les proportions de classes (stratification) et les groupes vidéo (aucune vidéo partagée entre plis), avec 5 plis.", "D8"),
            T("Test tenu à l'écart (hold-out)", "Ensemble jamais utilisé avant l'évaluation finale : 78 images issues de 43 vidéos.", "D8–D9"),
            T("Hachage SHA-256", "Fonction cryptographique qui associe à une entrée une empreinte de 256 bits. Elle sert ici à une sélection d'images déterministe et reproductible.", "D4"),
            T("Hyperparamètre", "Paramètre choisi avant l'apprentissage, non appris sur les données : k, poids, distance, C, γ, nombre de composantes.", "D7–D8"),
            T("Grille de recherche", "Liste de valeurs d'hyperparamètres testées en validation croisée ; la meilleure combinaison est retenue.", "D8"),
            T("Pipeline", "Chaîne d'opérations ajustées ensemble (StandardScaler → PCA → KNN/SVM), pour éviter que des statistiques du test fuient dans l'entraînement.", "D8"),
            T("Accuracy", "Proportion de prédictions correctes : (VP + VN) / total. Ici, 73,1 % pour le SVM.", "D9, D11"),
            T("Balanced accuracy", "Moyenne des rappels de chaque classe ; adaptée aux classes déséquilibrées. 71,8 % pour le SVM.", "D9"),
            T("Précision", "Parmi les exemples prédits d'une classe, part réellement de cette classe : VP / (VP + FP).", "D11"),
            T("Rappel", "Parmi les exemples réellement d'une classe, part correctement détectée : VP / (VP + FN). Bras levés : 85,7 % ; Assis : 54,5 %.", "D9, D11"),
            T("F1-score et F1 macro", "Moyenne harmonique de la précision et du rappel. Le F1 macro fait la moyenne des F1 des classes sans les pondérer par leur effectif.", "D3, D9, D11"),
            T("Matrice de confusion", "Tableau à double entrée (classe réelle × classe prédite) montrant les bons classements et les confusions. Exemple : 7 debout prédits assis et 7 assis prédits debout.", "D10"),
            T("Baseline majoritaire", "Modèle naïf qui prédit toujours la classe la plus fréquente (« Bras levés ») ; son accuracy est de 28,2 %.", "D9"),
            T("Intervalle de confiance à 95 % (IC 95 %)", "Fourchette estimée contenant la vraie performance avec un niveau de confiance de 95 %. Il est obtenu ici par bootstrap au niveau image (5 000 tirages, cf. rapport).", "D9, D11"),
            T("Robustesse", "Capacité d'un modèle ou d'un choix à rester valable sous perturbation ou face à une autre méthode. Le KNN sert de contrôle de robustesse du choix SVM.", "D11"),
            T("Multi-annotateurs", "Faire annoter les mêmes images par plusieurs personnes pour mesurer les désaccords et réduire le bruit des étiquettes ; c'est une piste d'amélioration.", "D14"),
            T("Strates démographiques", "Sous-groupes de population (âge, genre, morphologie, etc.) utilisés pour vérifier l'équité. Ils ne sont pas mesurés ici et restent à ajouter.", "D14"),
        ],
    },
    {
        "title": "3. Prétraitement, features et réduction de dimension",
        "intro": "Les transformations qui rendent une pose exploitable par un classifieur : normalisation géométrique, lissage temporel, standardisation et PCA.",
        "terms": [
            T("Prétraitement", "Ensemble des traitements effectués avant le modèle : normalisation de la résolution, lissage temporel, standardisation et réduction de dimension.", "D2, D5, D8"),
            T("Résolution normalisée / ratio d'aspect", "Redimensionnement à 960 × 720 pixels maximum en conservant le rapport largeur/hauteur, pour un coût homogène sans déformation.", "D5"),
            T("Feature", "Variable numérique d'entrée du classifieur. Ici, chaque pose est décrite par 99 features.", "D2–D3, D8"),
            T("Vecteur de features 99D", "Vecteur de 33 points × 3 axes (x, y, z) décrivant la configuration géométrique d'une pose.", "D2, D6, D8"),
            T("Normalisation géométrique", "Centrer les points sur le bassin puis diviser par la longueur du tronc : f = (P − P_bassin) / ‖P_épaules − P_bassin‖₂.", "D6"),
            T("Bassin (hip center)", "Milieu des hanches gauche et droite ; il sert d'origine au repère monde et à la normalisation.", "D6"),
            T("Longueur du tronc", "Distance entre le milieu des épaules et le milieu des hanches ; elle sert d'unité d'échelle dans la normalisation.", "D6"),
            T("Invariance à la translation / à l'échelle", "Propriété d'une feature qui ne change pas si la personne se déplace dans l'image ou change de taille apparente.", "D6"),
            T("StandardScaler", "Transformateur scikit-learn qui centre chaque feature (moyenne 0) et la divise par son écart-type. Il est ajusté sur le train de chaque pli.", "D8"),
            T("Standardisation", "Mise à l'échelle par moyenne et écart-type (z-score), à distinguer de la normalisation géométrique du squelette.", "D8"),
            T("PCA (analyse en composantes principales)", "Projection linéaire des features sur des axes orthogonaux maximisant la variance. Ici, 95 % de la variance est conservée avec 12 composantes.", "D3, D8, D13"),
            T("Variance expliquée", "Part de la variance totale des données conservée par les composantes principales retenues (95 % ici).", "D8"),
            T("Composante principale", "Nouvel axe orthogonal obtenu par combinaison linéaire des features. Douze composantes suffisent pour 95 % de la variance.", "D3, D8"),
            T("Filtre One Euro", "Filtre passe-bas adaptatif utilisé pour lisser les coordonnées tout en restant réactif aux mouvements rapides.", "D1, D5, D12"),
            T("f_c, f_min, β", "Paramètres du filtre One Euro : f_c = fréquence de coupure ; f_min = coupure minimale (1,0 Hz) ; β = réactivité (0,35). Formule : f_c = f_min + β · |vitesse lissée|.", "D5"),
            T("Vitesse lissée", "Dérivée filtrée de la coordonnée : plus elle est grande, plus la fréquence de coupure augmente et plus le filtre laisse passer le mouvement.", "D5"),
            T("Lissage temporel", "Réduction des variations rapides entre trames successives pour stabiliser les points et la classe prédite.", "D2, D5"),
            T("Vote majoritaire glissant", "La classe finale est la classe la plus fréquente parmi les 7 dernières prédictions ; la plus récente départage les égalités.", "D2, D5, D12"),
            T("Sautillage (jitter)", "Variation indésirable d'un point entre deux trames consécutives. Le filtre One Euro le réduit de 76,5 % dans notre test.", "D5, D15"),
            T("Bruit", "Perturbations aléatoires ajoutées à la séquence de test (σ = 2,4), avec des translations et rotations contrôlées.", "D5"),
            T("Séquence MPII perturbée", "Image MPII debout animée sur 60 trames avec de petites transformations, pour mesurer le lissage sans prétendre à une évaluation vidéo réelle.", "D5"),
        ],
    },
    {
        "title": "4. Modèles et apprentissage",
        "intro": "Les classifieurs KNN et SVM, leurs hyperparamètres, et les notions qui expliquent pourquoi le SVM RBF a été retenu.",
        "terms": [
            T("Apprentissage supervisé", "Apprendre une fonction à partir d'exemples étiquetés (features → posture).", "D2, D7"),
            T("Classification de posture", "Tâche qui attribue une des trois classes à une configuration de points clés.", "D2"),
            T("Classifieur", "Algorithme qui prédit une classe (et éventuellement des probabilités) à partir des features.", "D2, D7"),
            T("KNN (k plus proches voisins)", "Classifieur non paramétrique : la classe d'un exemple est votée par ses k plus proches voisins dans l'espace normalisé.", "D3, D7"),
            T("k (nombre de voisins)", "Hyperparamètre du KNN fixant le nombre de voisins consultés ; k = 9 ici.", "D7–D8"),
            T("Vote pondéré par 1/distance", "Chaque voisin a un poids inversement proportionnel à sa distance : les voisins les plus proches comptent davantage.", "D3, D7"),
            T("Distance euclidienne", "Distance L2 : racine de la somme des carrés des différences. Elle est utilisée avec le KNN retenu.", "D3, D7"),
            T("Distance de Manhattan", "Distance L1 : somme des différences absolues. Elle est testée dans la grille de recherche.", "D8"),
            T("Non paramétrique", "Sans nombre fixe de paramètres appris : le modèle KNN stocke les exemples d'entraînement et sa complexité croît avec les données.", "D3, D7"),
            T("SVM (Support Vector Machine)", "Classifieur à marge maximale ; avec un noyau RBF, il produit une frontière de décision non linéaire.", "D3, D7–D8"),
            T("Marge maximale", "Distance entre la frontière et les points d'entraînement les plus proches (vecteurs de support), que le SVM cherche à maximiser.", "D3, D7"),
            T("Noyau RBF (Radial Basis Function)", "Similarité exponentielle exp(−γ‖x − x'‖²) qui permet au SVM de séparer des classes non linéairement.", "D3, D7"),
            T("C et γ", "Hyperparamètres du SVM RBF : C = 10 pénalise les erreurs ; γ = 0,001 contrôle la portée de l'influence de chaque exemple (un petit γ donne une frontière plus lisse).", "D7–D8"),
            T("Frontière de décision", "Surface qui sépare les régions prédites pour chaque classe.", "D7"),
            T("Probabilités de Platt", "Transformation sigmoïde des scores SVM en probabilités. Elles ne sont pas calibrées ici et doivent être interprétées avec prudence.", "D7, D14"),
            T("Multiclasse", "Tâche comportant plus de deux classes ; KNN et SVM sont utilisés ici pour 3 classes.", "D7"),
            T("Compromis biais-variance", "Arbitrage entre un modèle trop simple (biais élevé, sous-apprentissage) et un modèle trop complexe (variance élevée, surapprentissage).", "D7"),
            T("Surapprentissage (overfitting)", "Modèle qui mémorise le train et généralise mal. Le risque augmente avec un réseau profond sur seulement 335 exemples.", "D7"),
            T("Réseau profond", "Réseau de neurones à nombreuses couches. Il n'est pas retenu ici à cause du petit effectif, du coût et de l'explicabilité.", "D7"),
            T("Gradient boosting", "Ensemble d'arbres construits séquentiellement pour corriger les erreurs précédentes. Non retenu dans le périmètre KNN/SVM.", "D7"),
            T("Explicabilité / interprétabilité", "Capacité à expliquer pourquoi une décision est prise. KNN et SVM sur peu de features sont plus faciles à justifier qu'un réseau profond.", "D3, D7"),
            T("Modèle par défaut", "Modèle présélectionné dans l'application : le SVM RBF (meilleur F1 macro et meilleure accuracy). Le KNN reste disponible pour comparaison.", "D3, D9"),
        ],
    },
    {
        "title": "5. Droit, éthique et ingénierie",
        "intro": "Les termes de conformité, de sécurité et de qualité qui encadrent l'usage du système et sa reproductibilité.",
        "terms": [
            T("RGPD", "Règlement général européen sur la protection des données (2016/679). Il encadre le traitement des données personnelles : finalité, minimisation, sécurité, droits des personnes.", "D14"),
            T("NIST AI RMF", "Cadre de gestion des risques des systèmes d'intelligence artificielle du NIST (2023). Il aide à documenter les risques et la supervision.", "D14"),
            T("Consentement", "Accord informé et libre d'une personne pour être filmée ou pour que ses données soient traitées ; nécessaire selon le contexte.", "D14"),
            T("Minimisation", "Principe de ne collecter que les données strictement nécessaires à la finalité poursuivie.", "D14"),
            T("Rétention", "Durée de conservation des données. Elle doit être définie et limitée dans le temps.", "D14"),
            T("Contrôle d'accès", "Limitation des personnes et applications autorisées à accéder aux images, vidéos et résultats.", "D14"),
            T("Humain dans la boucle", "Une personne garde la décision finale et vérifie les prédictions, surtout lorsqu'elles sont incertaines.", "D14"),
            T("Aide à la lecture / non-diagnostic", "Le système fournit une indication de posture à titre informatif. Il ne pose pas de diagnostic médical et ne remplace pas un professionnel.", "D14"),
            T("Test unitaire", "Test automatisé qui vérifie une petite partie du code. Le projet en compte 16.", "D13"),
            T("Reproductibilité", "Capacité à obtenir les mêmes résultats avec les mêmes données, versions et paramètres. Ici : hachage SHA-256, random_state=42, requirements figés.", "D13"),
            T("JSON / CSV", "Formats d'échange de données : JSON pour les résultats structurés, CSV pour les tableaux. Ils sont proposés au téléchargement et utilisés par les scripts.", "D13"),
            T("Traitement local", "Les images et le flux webcam sont traités sur la machine, sans envoi vers un service distant.", "D14"),
        ],
    },
]


SLIDE_INDEX: list[tuple[str, str, str]] = [
    ("1", "Titre — PoseVision Posture", "Sujet 9, estimation de pose, MediaPipe 33 points 3D, One Euro, KNN/SVM, MPII, webcam, CPU"),
    ("2", "Cahier des charges", "Prétraitement, extraction, apprentissage, reconnaissance ; BlazePose, features 99D, validation groupée, Streamlit, OpenCV, BODY_25"),
    ("3", "Pourquoi OpenPose, MediaPipe, KNN et SVM ?", "OpenPose BODY_25, PAF, Caffe, baseline, 2D/3D, coordonnées monde, API Python, KNN, SVM RBF, marge maximale, noyau RBF, PCA, F1 macro"),
    ("4", "MPII Human Pose", "MPII, standing/sitting, règle géométrique Bras levés, classes, train/test, vidéos, SHA-256, fuite de données"),
    ("5", "Prétraitement et One Euro", "Résolution normalisée, ratio d'aspect, One Euro, f_c, f_min, β, lissage, vote majoritaire, jitter, bruit, trame"),
    ("6", "MediaPipe Pose : 33 points 3D", "BlazePose, model_complexity=1, coordonnées image/monde, bassin, longueur du tronc, visibilité, présence, 99 features, normalisation, latence"),
    ("7", "Pourquoi KNN et SVM ?", "KNN, k, vote pondéré, distance euclidienne, non paramétrique, SVM RBF, C, γ, biais-variance, Platt, réseau profond, gradient boosting, surapprentissage, explicabilité"),
    ("8", "Protocole sans fuite", "StandardScaler, PCA, variance expliquée, plis, StratifiedGroupKFold(5), groupes = vidéos, grille, hyperparamètres, data leakage, test tenu à l'écart, Manhattan"),
    ("9", "Résultats KNN / SVM", "Accuracy, balanced accuracy, F1 macro, IC 95 %, baseline majoritaire, rappel, KNN vs SVM"),
    ("10", "Analyse des erreurs", "Matrice de confusion, étiquette d'activité, repère de sol, occultation, hanches/genoux/chevilles, ratios de hauteur"),
    ("11", "Choix final du SVM", "F1 macro en validation, accuracy en test, rappels par classe, écart, IC 95 %, robustesse"),
    ("12", "Temps réel", "Capture, mode suivi, features, One Euro, SVM, probabilités, squelette, FPS, images/s, OpenCV, Streamlit"),
    ("13", "Application et reproductibilité", "Streamlit, OpenCV, JSON, CSV, tests unitaires, reproductibilité"),
    ("14", "Limites et éthique", "Étiquettes, biais, multi-annotateurs, strates démographiques, calibration, repère de sol, RGPD, NIST AI RMF, consentement, minimisation, rétention, contrôle d'accès, humain dans la boucle"),
    ("15", "Conclusion", "Accuracy, images de test, jitter, MediaPipe, KNN/SVM, MPII, One Euro, webcam, Streamlit, FPS"),
]


def all_terms() -> list[dict[str, str]]:
    return [term for section in SECTIONS for term in section["terms"]]


def write_markdown() -> None:
    n = len(all_terms())
    lines = [
        "# Glossaire technique — Soutenance Sujet 9 (15 diapositives)",
        "",
        "**PoseVision Posture — de la pose 3D MediaPipe à la reconnaissance de posture**  ",
        f"**{n} termes et acronymes définis · 5 catégories · index par diapositive**",
        "",
        "Ce glossaire recense les termes techniques et acronymes employés dans la soutenance "
        "`Soutenance_Sujet9_Posture.pptx` (15 diapositives), texte des diapositives et notes de présentation. "
        "Les renvois **D1** à **D15** désignent les diapositives. Quelques notions associées sont ajoutées "
        "lorsqu'elles éclairent un terme du PowerPoint.",
        "",
        "## Sommaire",
        "",
    ]
    for section in SECTIONS:
        lines.append(f"{section['title']} ({len(section['terms'])} termes)")
    lines += ["6. Index des termes par diapositive", "7. Cinq distinctions à maîtriser", ""]
    for i, section in enumerate(SECTIONS, 1):
        lines += [f"## {section['title']}", "", section["intro"], "", "| Terme | Définition | Diapos |", "|---|---|---|"]
        for term in section["terms"]:
            definition = term["definition"].replace("|", "\\|")
            lines.append(f"| **{term['term']}** | {definition} | {term['slides']} |")
        lines.append("")
    lines += [
        "## 6. Index des termes par diapositive",
        "",
        "| Diapo | Titre | Termes à retenir |",
        "|---|---|---|",
    ]
    for number, title, terms in SLIDE_INDEX:
        lines.append(f"| D{number} | {title} | {terms} |")
    lines += [
        "",
        "## 7. Cinq distinctions à maîtriser",
        "",
        "- **Accuracy vs F1 macro** : l'accuracy compte tous les exemples également ; le F1 macro moyenne les F1 des classes sans tenir compte de leur effectif.",
        "- **Normalisation géométrique vs standardisation** : la première centre le squelette sur le bassin et le divise par la longueur du tronc ; la seconde centre et réduit chaque feature par son écart-type.",
        "- **KNN vs SVM** : KNN vote par voisinage sans frontière apprise ; SVM apprend une frontière à marge maximale, non linéaire avec le noyau RBF.",
        "- **Latence vs FPS** : la latence est le temps d'un traitement ; le FPS mesure le nombre de trames traitées par seconde.",
        "- **Validation vs test** : la validation sert à choisir les hyperparamètres ; le test, tenu à l'écart, sert uniquement à l'évaluation finale.",
        "",
        "## Références pour approfondir",
        "",
        "- MediaPipe Pose (Google AI Edge) : https://ai.google.dev/edge/mediapipe/solutions/vision/pose_landmarker",
        "- OpenPose (CMU) : https://github.com/CMU-Perceptual-Computing-Lab/openpose",
        "- MPII Human Pose : https://www.mpi-inf.mpg.de/departments/computer-vision-and-machine-learning/software-and-datasets/mpii-human-pose-dataset",
        "- scikit-learn — glossaire : https://scikit-learn.org/stable/glossary.html",
        "- Filtre One Euro : Casiez, Roussel et Vogel (CHI 2012).",
        "- RGPD : Règlement (UE) 2016/679 ; NIST AI RMF 1.0 (2023).",
        "",
        "---",
        "",
        "Document de révision rédigé pour le projet **PoseVision Posture — Sujet 9**, EMSI, 2026–2027.",
    ]
    MD_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


def add_cover(doc: Document, n_terms: int) -> None:
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    row = table.rows[0]
    row.height = Cm(10.6)
    row.height_rule = WD_ROW_HEIGHT_RULE.EXACTLY
    cell = table.cell(0, 0)
    set_cell_width(cell, TEXT_WIDTH_CM)
    shade_cell(cell, INK)
    set_cell_margins(cell, top=0.6, bottom=0.55, start=0.8, end=0.8)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_after = Pt(10)
    r = p.add_run("SOUTENANCE SUJET 9  ·  VISION ARTIFICIELLE  ·  IA & BIG DATA")
    set_run_font(r, "Calibri", 9.2, "F4C7A8", True)
    p = cell.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 0.95
    r = p.add_run("Glossaire\ntechnique")
    set_run_font(r, "Georgia", 40, "FFF8EC", True)
    p = cell.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_after = Pt(12)
    r = p.add_run("Tous les mots-clés, acronymes et notions\nde la soutenance de 15 diapositives")
    set_run_font(r, "Georgia", 17, "FFF8EC")
    p = cell.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run(f"{n_terms} termes définis  ·  5 catégories  ·  index par diapositive")
    set_run_font(r, "Calibri", 10, "C7D9DE")

    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(12)
    for text, size, color, bold, italic, font in [
        ("PoseVision Posture", 20, INK, True, False, "Georgia"),
        ("De la pose 3D MediaPipe (33 points) à la reconnaissance de posture par KNN et SVM", 11.5, INK, False, False, "Calibri"),
        ("MediaPipe Pose · One Euro · MPII Human Pose · KNN / SVM · webcam temps réel", 10.5, MUTED, False, False, "Calibri"),
    ]:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(4)
        r = p.add_run(text)
        set_run_font(r, font, size, color, bold, italic)
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(20)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run(CFG["etablissement"])
    set_run_font(r, "Georgia", 13, INK, True)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run(CFG["filiere"] + "  ·  " + CFG["annee_universitaire"])
    set_run_font(r, "Calibri", 9.8, MUTED)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(16)
    r = p.add_run("Document de révision  ·  version 1.0  ·  décembre 2026")
    set_run_font(r, "Calibri", 8.5, MUTED, italic=True)
    doc.add_page_break()


def configure_glossary_doc(doc: Document) -> None:
    configure_styles(doc)
    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(1.8)
    section.bottom_margin = Cm(1.6)
    section.left_margin = Cm(1.9)
    section.right_margin = Cm(1.9)
    section.header_distance = Cm(0.8)
    section.footer_distance = Cm(0.72)
    section.different_first_page_header_footer = True
    hp = section.header.paragraphs[0]
    hp.text = ""
    hp.alignment = WD_ALIGN_PARAGRAPH.LEFT
    hp.paragraph_format.tab_stops.add_tab_stop(Cm(17.2), 2)
    hp.paragraph_format.space_after = Pt(0)
    r = hp.add_run("PoseVision  ·  Sujet 9 — Glossaire technique")
    set_run_font(r, "Calibri", 8, MUTED, True)
    r = hp.add_run("\tSoutenance · 15 diapositives")
    set_run_font(r, "Calibri", 8, MUTED)
    add_bottom_border(hp, color=GRID, size=4, space=2)
    fp = section.footer.paragraphs[0]
    fp.text = ""
    fp.alignment = WD_ALIGN_PARAGRAPH.LEFT
    fp.paragraph_format.tab_stops.add_tab_stop(Cm(17.2), 2)
    fp.paragraph_format.space_before = Pt(0)
    r = fp.add_run("Glossaire technique — PoseVision Posture  ·  " + CFG["annee_universitaire"])
    set_run_font(r, "Calibri", 8, MUTED)
    r = fp.add_run("\tPage ")
    set_run_font(r, "Calibri", 8, MUTED)
    add_page_field(fp)


def add_heading(doc: Document, text: str, size: float = 17, before: float = 4, after: float = 5) -> None:
    p = doc.add_paragraph(style="Heading 1")
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.space_after = Pt(after)
    r = p.add_run(text)
    set_run_font(r, "Georgia", size, INK, True)


def add_subheading(doc: Document, text: str, size: float = 11.5) -> None:
    p = doc.add_paragraph(style="Heading 2")
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(3)
    r = p.add_run(text)
    set_run_font(r, "Calibri", size, INK, True)


def add_body(doc: Document, text: str, size: float = 10.0, after: float = 5) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    set_paragraph_spacing(p, 0, after, 1.08)
    add_rich(p, text, size=size, color=INK)


def add_bullets(doc: Document, items: list[str], size: float = 9.8) -> None:
    for item in items:
        p = doc.add_paragraph(style="List Bullet")
        p.paragraph_format.left_indent = Cm(0.55)
        p.paragraph_format.first_line_indent = Cm(-0.3)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1.06
        add_rich(p, item, size=size, color=INK)


def add_glossary_table(doc: Document, terms: list[dict[str, str]]) -> None:
    table = doc.add_table(rows=1, cols=3)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_table_borders(table, color=GRID, size=4)
    widths = [4.0, 10.1, 2.3]
    headers = ["Terme", "Définition", "Diapos"]
    for j, (cell, text_h) in enumerate(zip(table.rows[0].cells, headers)):
        set_cell_width(cell, widths[j])
        shade_cell(cell, INK)
        set_cell_margins(cell, top=0.09, bottom=0.08, start=0.12, end=0.1)
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if j == 2 else WD_ALIGN_PARAGRAPH.LEFT
        r = p.add_run(text_h)
        set_run_font(r, "Calibri", 9.0, "FFFFFF", True)
    set_repeat_table_header(table.rows[0])
    set_row_cant_split(table.rows[0])
    for i, term in enumerate(terms):
        row = table.add_row()
        set_row_cant_split(row)
        for j, value in enumerate((term["term"], term["definition"], term["slides"])):
            cell = row.cells[j]
            set_cell_width(cell, widths[j])
            shade_cell(cell, "F7F2E9" if i % 2 == 0 else "FFFFFF")
            set_cell_margins(cell, top=0.075, bottom=0.07, start=0.12, end=0.1)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.line_spacing = 1.03
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if j == 2 else WD_ALIGN_PARAGRAPH.LEFT
            add_rich(p, value, size=8.6 if j == 1 else 8.9, color=(INK if j != 2 else CORAL), bold=(j == 0 or j == 2))
    for j, width in enumerate(widths):
        table.columns[j].width = Cm(width)


def add_index_table(doc: Document) -> None:
    table = doc.add_table(rows=1, cols=3)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_table_borders(table, color=GRID, size=4)
    widths = [1.2, 4.1, 10.9]
    for j, (cell, text_h) in enumerate(zip(table.rows[0].cells, ["Diapo", "Titre", "Termes techniques à retenir"])):
        set_cell_width(cell, widths[j])
        shade_cell(cell, INK)
        set_cell_margins(cell, top=0.09, bottom=0.08, start=0.12, end=0.1)
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(text_h)
        set_run_font(r, "Calibri", 8.9, "FFFFFF", True)
    set_repeat_table_header(table.rows[0])
    set_row_cant_split(table.rows[0])
    for i, (number, title, terms) in enumerate(SLIDE_INDEX):
        row = table.add_row()
        set_row_cant_split(row)
        for j, value in enumerate((number, title, terms)):
            cell = row.cells[j]
            set_cell_width(cell, widths[j])
            shade_cell(cell, "F7F2E9" if i % 2 == 0 else "FFFFFF")
            set_cell_margins(cell, top=0.075, bottom=0.07, start=0.12, end=0.1)
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.03
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if j == 0 else WD_ALIGN_PARAGRAPH.LEFT
            add_rich(p, value, size=8.5 if j == 2 else 9.0, color=(CORAL if j == 0 else INK), bold=(j == 0 or j == 1))
    for j, width in enumerate(widths):
        table.columns[j].width = Cm(width)


def build_docx() -> None:
    n_terms = len(all_terms())
    doc = Document()
    configure_glossary_doc(doc)
    add_cover(doc, n_terms)

    # Mode d'emploi + sommaire
    add_heading(doc, "Comment utiliser ce glossaire", size=18, before=0, after=6)
    add_body(doc, f"Ce document rassemble **{n_terms} termes et acronymes techniques** recensés dans la soutenance "
                  "`Soutenance_Sujet9_Posture.pptx` (texte des 15 diapositives et notes de présentation). "
                  "Chaque fiche donne une définition courte, le rôle du terme dans le projet et les diapositives où il apparaît (D1 à D15). "
                  "Les définitions sont rédigées pour être comprises par un jury d'ingénierie ; elles ne remplacent pas les cours ni la documentation officielle.")
    add_bullets(doc, [
        "**Par catégorie** : cinq sections thématiques (pose et temps réel ; données et évaluation ; features et prétraitement ; modèles ; droit et ingénierie).",
        "**Repère D1–D15** : indique la ou les diapositives où le terme est employé. « Notion associée » signale un complément utile qui n'est pas écrit mot pour mot sur une diapositive.",
        "**Index par diapositive** : la sixième partie liste, pour chaque slide, les termes à savoir expliquer.",
        "**Cinq distinctions** : la dernière partie signale les confusions les plus fréquentes (accuracy/F1, normalisation/standardisation, etc.).",
    ], size=9.8)
    add_subheading(doc, "Sommaire")
    for section in SECTIONS:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(2)
        add_rich(p, f"{section['title']}  ", size=10, color=INK, bold=True)
        r = p.add_run(f"({len(section['terms'])} termes)")
        set_run_font(r, "Calibri", 9, MUTED)
    for text in ("6. Index des termes par diapositive", "7. Cinq distinctions à maîtriser"):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(2)
        add_rich(p, text, size=10, color=INK, bold=True)

    # Sections
    for i, section in enumerate(SECTIONS):
        doc.add_page_break()
        add_heading(doc, section["title"], size=17, before=0, after=4)
        add_body(doc, section["intro"], size=9.6, after=6)
        add_glossary_table(doc, section["terms"])

    # Index par diapositive
    doc.add_page_break()
    add_heading(doc, "6. Index des termes par diapositive", size=17, before=0, after=4)
    add_body(doc, "Pour chaque diapositive de la soutenance, voici les termes techniques à savoir définir et relier au projet.", size=9.6, after=6)
    add_index_table(doc)

    # Distinctions
    doc.add_page_break()
    add_heading(doc, "7. Cinq distinctions à maîtriser", size=18, before=0, after=6)
    distinctions = [
        ("Accuracy vs F1 macro", "L'accuracy compte tous les exemples également. Le F1 macro fait la moyenne des F1 des classes sans les pondérer par leur effectif ; il protège contre l'illusion d'un bon score sur une classe majoritaire."),
        ("Normalisation géométrique vs standardisation", "La normalisation géométrique centre le squelette sur le bassin et le divise par la longueur du tronc (invariance à la position et à l'échelle). La standardisation centre chaque feature et la divise par son écart-type (z-score), à l'intérieur du pipeline d'apprentissage."),
        ("KNN vs SVM", "KNN est non paramétrique et vote selon les k voisins les plus proches après PCA. SVM apprend une frontière à marge maximale ; le noyau RBF la rend non linéaire. Ici, le SVM gagne en validation et en test, surtout sur les bras levés."),
        ("Latence vs FPS", "La latence est le temps nécessaire à un traitement (≈41 ms pour MediaPipe, <1 ms pour le SVM). Le FPS mesure un débit (≈33 images/s sur la vidéo de démonstration). Un système peut avoir une faible latence et un FPS limité par la capture ou l'affichage."),
        ("Validation vs test", "La validation sert à choisir les hyperparamètres et à comparer les modèles. Le test, tenu à l'écart et regardé une seule fois, sert à estimer la performance finale. Ici : validation croisée groupée par vidéo sur 335 images, test sur 78 images issues de 43 vidéos."),
    ]
    for term, text in distinctions:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run(term)
        set_run_font(r, "Calibri", 10.5, CORAL, True)
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.left_indent = Cm(0.35)
        set_paragraph_spacing(p, 0, 7, 1.08)
        add_rich(p, text, size=9.9, color=INK)
    add_subheading(doc, "Références pour approfondir")
    for ref in (
        "MediaPipe Pose (Google AI Edge) — https://ai.google.dev/edge/mediapipe/solutions/vision/pose_landmarker",
        "OpenPose (CMU) — https://github.com/CMU-Perceptual-Computing-Lab/openpose",
        "MPII Human Pose — https://www.mpi-inf.mpg.de/departments/computer-vision-and-machine-learning/software-and-datasets/mpii-human-pose-dataset",
        "scikit-learn — Glossary of Common Terms and API Elements — https://scikit-learn.org/stable/glossary.html",
        "Casiez, G., Roussel, N. et Vogel, D. (2012). 1€ Filter: A Simple Speed-based Low-pass Filter for Noisy Input in Interactive Systems. CHI.",
        "RGPD — Règlement (UE) 2016/679 ; NIST AI RMF 1.0 (2023).",
    ):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.35)
        p.paragraph_format.space_after = Pt(2)
        add_rich(p, ref, size=8.8, color=MUTED)
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Document de révision — PoseVision Posture, Sujet 9, EMSI, 2026–2027")
    set_run_font(r, "Calibri", 8.4, MUTED, italic=True)

    doc.core_properties.title = "Glossaire technique — Soutenance Sujet 9 (15 diapositives)"
    doc.core_properties.subject = "Définitions des termes techniques de la soutenance PoseVision Posture"
    doc.core_properties.author = ", ".join(CFG["etudiants"])
    doc.core_properties.language = "fr-FR"
    doc.save(str(DOCX_PATH))
    print(f"DOCX écrit : {DOCX_PATH}")


def main() -> None:
    DOCS.mkdir(parents=True, exist_ok=True)
    n = len(all_terms())
    write_markdown()
    build_docx()
    print(f"Markdown écrit : {MD_PATH}")
    print(f"Termes : {n} | sections : {len(SECTIONS)}")
    (DOCS / "glossaire_metadata.json").write_text(
        json.dumps({"terms": n, "sections": [{"title": s["title"], "count": len(s["terms"])} for s in SECTIONS]}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
