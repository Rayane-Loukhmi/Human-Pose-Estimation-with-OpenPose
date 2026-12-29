# Glossaire technique — Soutenance Sujet 9 (15 diapositives)

**PoseVision Posture — de la pose 3D MediaPipe à la reconnaissance de posture**  
**116 termes et acronymes définis · 5 catégories · index par diapositive**

Ce glossaire recense les termes techniques et acronymes employés dans la soutenance `Soutenance_Sujet9_Posture.pptx` (15 diapositives), texte des diapositives et notes de présentation. Les renvois **D1** à **D15** désignent les diapositives. Quelques notions associées sont ajoutées lorsqu'elles éclairent un terme du PowerPoint.

## Sommaire

1. Pose, modèles de vision et temps réel (32 termes)
2. Données, protocole et évaluation (29 termes)
3. Prétraitement, features et réduction de dimension (21 termes)
4. Modèles et apprentissage (22 termes)
5. Droit, éthique et ingénierie (12 termes)
6. Index des termes par diapositive
7. Cinq distinctions à maîtriser

## 1. Pose, modèles de vision et temps réel

Les notions qui permettent de comprendre ce que le système observe, quels outils il utilise et comment il produit une réponse en temps réel.

| Terme | Définition | Diapos |
|---|---|---|
| **Estimation de pose humaine (Human Pose Estimation)** | Localiser dans une image ou une vidéo des points anatomiques (articulations, visage, mains, pieds) et les organiser en squelette. Ici, la pose est l'étape intermédiaire avant la classification de posture. | D1–D2, D6 |
| **Point clé / landmark** | Position caractéristique du corps (épaule, genou, etc.), généralement décrite par (x, y) et une confiance. MediaPipe ajoute z, la visibilité et la présence. | D2, D6 |
| **Squelette** | Représentation graphique d'une pose : les points clés sont les nœuds, les segments entre points sont les arêtes. | D2, D12 |
| **Pose 2D** | Coordonnées des points dans le plan de l'image. C'est le format produit par OpenPose BODY_25 dans la version 1. | D3 |
| **Pose 3D** | Coordonnées x, y et z d'un point. MediaPipe fournit des points « image » avec un z relatif et des points « monde » en 3D ; la profondeur reste une estimation. | D1, D6 |
| **OpenPose** | Bibliothèque et méthode d'estimation de pose multi-personnes (CMU) fondée sur des cartes de chaleur et des champs PAF. Elle reste la référence méthodologique et la baseline de la version 1. | D1–D3, D13 |
| **BODY_25** | Topologie OpenPose à 25 points 2D (dont le bassin et les pieds) et 26 membres. Sortie 2D, utilisée comme référence et non pour les features du classifieur. | D2–D3, D13 |
| **Part Affinity Fields (PAF)** | Champs vectoriels 2D prédits le long des membres pour relier les points candidats d'une même personne (OpenPose). | D3 |
| **Bottom-up** | Stratégie qui détecte tous les points puis les regroupe en personnes, par opposition au top-down (détecter chaque personne puis l'estimer). OpenPose est bottom-up. | D3 (notion associée) |
| **Caffe** | Framework d'apprentissage profond d'origine. Les poids OpenPose BODY_25 sont des fichiers Caffe (.caffemodel / .prototxt), chargés par OpenCV DNN dans la version 1. | D3 |
| **Multi-personnes** | Capacité à traiter plusieurs personnes dans une même image. OpenPose le fait en une passe réseau, avec un groupement ultérieur des points. | D3 |
| **Baseline** | Référence simple à laquelle comparer un modèle. Ici : OpenPose BODY_25 comme baseline méthodologique de la v1 et la classe majoritaire comme baseline de classification. | D3, D9 |
| **MediaPipe** | Framework de pipelines de perception de Google (vision, audio, etc.) exécutables localement, sur CPU ou mobile. | D2, D6 |
| **MediaPipe Pose (BlazePose)** | Solution de MediaPipe fondée sur l'architecture BlazePose : elle retourne 33 points clés 3D par personne et fonctionne ici sur CPU. | D1–D2, D6 |
| **BlazePose** | Architecture légère de détection et d'estimation de pose utilisée par MediaPipe Pose ; elle combine détection de la personne et régression des points. | D2–D3, D6 |
| **model_complexity=1** | Paramètre de MediaPipe qui choisit la capacité du modèle Pose (0 = Lite, 1 = Full, 2 = Heavy selon la version). Le réglage 1 est utilisé ici, sans GPU. | D6 |
| **Coordonnées image** | Coordonnées normalisées dans l'image : x et y dans [0, 1], z relatif. Elles sont faciles à superposer sur l'image mais dépendent du cadrage et de la résolution. | D6 |
| **Coordonnées monde** | Coordonnées 3D exprimées en mètres dans un repère centré sur le bassin, indépendantes de la position dans l'image. Ce sont les 99 features du classifieur. | D3, D6 |
| **Visibilité** | Score dans [0, 1] indiquant si un point est visible dans l'image. Il est utilisé pour l'affichage et le contrôle qualité. | D6 |
| **Présence** | Score dans [0, 1] indiquant si le point est présent dans le cadre, même partiellement hors champ. C'est une sortie de MediaPipe. | D6 |
| **Confiance** | Score associé à une prédiction (classe de posture, visibilité). La confiance de classe du SVM n'est pas calibrée : elle sert à trier les cas, pas à garantir la justesse. | D1, D6, D14 |
| **Inférence** | Exécution d'un modèle déjà entraîné sur de nouvelles données, par opposition à l'entraînement. L'inférence SVM prend moins d'une milliseconde ; l'extraction MediaPipe environ 41 ms. | D7, D12 |
| **CPU / GPU** | Processeur central / processeur graphique. Tout le projet tourne sur CPU, sans GPU, pour rester portable et reproductible. | D1–D3, D6, D12 |
| **API Python** | Interface de programmation en Python. Ici, l'appel `mediapipe.solutions.pose.Pose` encapsule le modèle d'extraction. | D3, D6 |
| **OpenCV** | Bibliothèque de vision par ordinateur utilisée pour lire images et vidéos, accéder à la webcam, dessiner le squelette et afficher la fenêtre temps réel. | D2, D12–D13 |
| **Streamlit** | Framework Python qui transforme un script en application web interactive ; utilisé pour `app/posture_app.py`. | D2, D12–D13 |
| **Webcam** | Caméra reliée à l'ordinateur. Elle sert soit à prendre une photo dans Streamlit, soit à un flux continu via `scripts/webcam_demo.py`. | D1–D2, D12 |
| **Temps réel** | Traitement dont la latence est assez faible pour un retour interactif. Ici environ 33 images/s sur la vidéo de démonstration ; ce n'est pas une garantie de temps réel strict. | D1–D2, D12 |
| **FPS / images par seconde** | Débit de trames traitées par seconde ; mesure de fluidité (environ 33 images/s, soit 33 FPS). | D12 |
| **Latence** | Temps nécessaire pour produire une sortie : extraction MediaPipe médiane 40,5 ms, SVM moins de 1 ms. À ne pas confondre avec le débit (FPS). | D6–D7, D12 |
| **Trame (frame)** | Image unique d'une vidéo. La séquence d'évaluation temporelle comporte 60 trames. | D5, D12 |
| **Mode suivi** | Mode vidéo de MediaPipe où les points de la trame précédente aident la trame suivante (`static_image_mode=False`), ce qui réduit les changements brutaux. | D12 |

## 2. Données, protocole et évaluation

Les termes liés à MPII, à la séparation des données et aux métriques qui justifient le choix du modèle.

| Terme | Définition | Diapos |
|---|---|---|
| **MPII Human Pose** | Jeu de données de référence (Max Planck Institute, CVPR 2014) : environ 25 000 images, 16 points de pose et une activité par image. | D4 |
| **Jeu de données (dataset)** | Ensemble structuré d'images et d'annotations utilisé pour l'entraînement et l'évaluation. | D4 |
| **Annotation** | Information de référence produite par un humain (points, classe, visibilité). MPII fournit les activités et les points 2D. | D4, D14 |
| **Classe / étiquette** | Catégorie cible d'un problème de classification : ici Debout, Assis ou Bras levés. | D2, D4 |
| **Activité MPII (standing / sitting)** | Libellé d'activité associé à l'image. « standing » définit la classe Debout et « sitting » la classe Assis. | D4, D10 |
| **Règle géométrique « Bras levés »** | Définition opérationnelle : les deux poignets annotés sont visibles et situés au-dessus des épaules et du cou. Ce n'est pas une activité officielle MPII. | D4, D14 |
| **Jeu d'entraînement / jeu de test** | Parties distinctes des données : le train sert à apprendre, le test à évaluer une seule fois. Il y a 335 images dans le train et 78 dans le test après extraction. | D4, D8–D9 |
| **Validation** | Sous-ensemble ou protocole qui sert à choisir les hyperparamètres et à estimer la performance sans toucher au test. | D8 |
| **Fuite de données (data leakage)** | Situation où une information du test ou de la validation influence l'entraînement ou le choix des features, ce qui gonfle artificiellement les scores. | D8, D13 |
| **Groupes = vidéos** | Toutes les images d'une même vidéo source sont traitées comme un groupe indivisible : elles ne peuvent pas être réparties entre train et test. | D4, D8 |
| **Validation croisée (cross-validation)** | Découpage répété du train en plusieurs plis pour évaluer un modèle et régler ses hyperparamètres. | D8 |
| **Pli (fold)** | Une des découpes de la validation croisée. Ici, cinq plis. | D8, D13 |
| **StratifiedGroupKFold(5)** | Variante de validation croisée de scikit-learn qui respecte à la fois les proportions de classes (stratification) et les groupes vidéo (aucune vidéo partagée entre plis), avec 5 plis. | D8 |
| **Test tenu à l'écart (hold-out)** | Ensemble jamais utilisé avant l'évaluation finale : 78 images issues de 43 vidéos. | D8–D9 |
| **Hachage SHA-256** | Fonction cryptographique qui associe à une entrée une empreinte de 256 bits. Elle sert ici à une sélection d'images déterministe et reproductible. | D4 |
| **Hyperparamètre** | Paramètre choisi avant l'apprentissage, non appris sur les données : k, poids, distance, C, γ, nombre de composantes. | D7–D8 |
| **Grille de recherche** | Liste de valeurs d'hyperparamètres testées en validation croisée ; la meilleure combinaison est retenue. | D8 |
| **Pipeline** | Chaîne d'opérations ajustées ensemble (StandardScaler → PCA → KNN/SVM), pour éviter que des statistiques du test fuient dans l'entraînement. | D8 |
| **Accuracy** | Proportion de prédictions correctes : (VP + VN) / total. Ici, 73,1 % pour le SVM. | D9, D11 |
| **Balanced accuracy** | Moyenne des rappels de chaque classe ; adaptée aux classes déséquilibrées. 71,8 % pour le SVM. | D9 |
| **Précision** | Parmi les exemples prédits d'une classe, part réellement de cette classe : VP / (VP + FP). | D11 |
| **Rappel** | Parmi les exemples réellement d'une classe, part correctement détectée : VP / (VP + FN). Bras levés : 85,7 % ; Assis : 54,5 %. | D9, D11 |
| **F1-score et F1 macro** | Moyenne harmonique de la précision et du rappel. Le F1 macro fait la moyenne des F1 des classes sans les pondérer par leur effectif. | D3, D9, D11 |
| **Matrice de confusion** | Tableau à double entrée (classe réelle × classe prédite) montrant les bons classements et les confusions. Exemple : 7 debout prédits assis et 7 assis prédits debout. | D10 |
| **Baseline majoritaire** | Modèle naïf qui prédit toujours la classe la plus fréquente (« Bras levés ») ; son accuracy est de 28,2 %. | D9 |
| **Intervalle de confiance à 95 % (IC 95 %)** | Fourchette estimée contenant la vraie performance avec un niveau de confiance de 95 %. Il est obtenu ici par bootstrap au niveau image (5 000 tirages, cf. rapport). | D9, D11 |
| **Robustesse** | Capacité d'un modèle ou d'un choix à rester valable sous perturbation ou face à une autre méthode. Le KNN sert de contrôle de robustesse du choix SVM. | D11 |
| **Multi-annotateurs** | Faire annoter les mêmes images par plusieurs personnes pour mesurer les désaccords et réduire le bruit des étiquettes ; c'est une piste d'amélioration. | D14 |
| **Strates démographiques** | Sous-groupes de population (âge, genre, morphologie, etc.) utilisés pour vérifier l'équité. Ils ne sont pas mesurés ici et restent à ajouter. | D14 |

## 3. Prétraitement, features et réduction de dimension

Les transformations qui rendent une pose exploitable par un classifieur : normalisation géométrique, lissage temporel, standardisation et PCA.

| Terme | Définition | Diapos |
|---|---|---|
| **Prétraitement** | Ensemble des traitements effectués avant le modèle : normalisation de la résolution, lissage temporel, standardisation et réduction de dimension. | D2, D5, D8 |
| **Résolution normalisée / ratio d'aspect** | Redimensionnement à 960 × 720 pixels maximum en conservant le rapport largeur/hauteur, pour un coût homogène sans déformation. | D5 |
| **Feature** | Variable numérique d'entrée du classifieur. Ici, chaque pose est décrite par 99 features. | D2–D3, D8 |
| **Vecteur de features 99D** | Vecteur de 33 points × 3 axes (x, y, z) décrivant la configuration géométrique d'une pose. | D2, D6, D8 |
| **Normalisation géométrique** | Centrer les points sur le bassin puis diviser par la longueur du tronc : f = (P − P_bassin) / ‖P_épaules − P_bassin‖₂. | D6 |
| **Bassin (hip center)** | Milieu des hanches gauche et droite ; il sert d'origine au repère monde et à la normalisation. | D6 |
| **Longueur du tronc** | Distance entre le milieu des épaules et le milieu des hanches ; elle sert d'unité d'échelle dans la normalisation. | D6 |
| **Invariance à la translation / à l'échelle** | Propriété d'une feature qui ne change pas si la personne se déplace dans l'image ou change de taille apparente. | D6 |
| **StandardScaler** | Transformateur scikit-learn qui centre chaque feature (moyenne 0) et la divise par son écart-type. Il est ajusté sur le train de chaque pli. | D8 |
| **Standardisation** | Mise à l'échelle par moyenne et écart-type (z-score), à distinguer de la normalisation géométrique du squelette. | D8 |
| **PCA (analyse en composantes principales)** | Projection linéaire des features sur des axes orthogonaux maximisant la variance. Ici, 95 % de la variance est conservée avec 12 composantes. | D3, D8, D13 |
| **Variance expliquée** | Part de la variance totale des données conservée par les composantes principales retenues (95 % ici). | D8 |
| **Composante principale** | Nouvel axe orthogonal obtenu par combinaison linéaire des features. Douze composantes suffisent pour 95 % de la variance. | D3, D8 |
| **Filtre One Euro** | Filtre passe-bas adaptatif utilisé pour lisser les coordonnées tout en restant réactif aux mouvements rapides. | D1, D5, D12 |
| **f_c, f_min, β** | Paramètres du filtre One Euro : f_c = fréquence de coupure ; f_min = coupure minimale (1,0 Hz) ; β = réactivité (0,35). Formule : f_c = f_min + β · \|vitesse lissée\|. | D5 |
| **Vitesse lissée** | Dérivée filtrée de la coordonnée : plus elle est grande, plus la fréquence de coupure augmente et plus le filtre laisse passer le mouvement. | D5 |
| **Lissage temporel** | Réduction des variations rapides entre trames successives pour stabiliser les points et la classe prédite. | D2, D5 |
| **Vote majoritaire glissant** | La classe finale est la classe la plus fréquente parmi les 7 dernières prédictions ; la plus récente départage les égalités. | D2, D5, D12 |
| **Sautillage (jitter)** | Variation indésirable d'un point entre deux trames consécutives. Le filtre One Euro le réduit de 76,5 % dans notre test. | D5, D15 |
| **Bruit** | Perturbations aléatoires ajoutées à la séquence de test (σ = 2,4), avec des translations et rotations contrôlées. | D5 |
| **Séquence MPII perturbée** | Image MPII debout animée sur 60 trames avec de petites transformations, pour mesurer le lissage sans prétendre à une évaluation vidéo réelle. | D5 |

## 4. Modèles et apprentissage

Les classifieurs KNN et SVM, leurs hyperparamètres, et les notions qui expliquent pourquoi le SVM RBF a été retenu.

| Terme | Définition | Diapos |
|---|---|---|
| **Apprentissage supervisé** | Apprendre une fonction à partir d'exemples étiquetés (features → posture). | D2, D7 |
| **Classification de posture** | Tâche qui attribue une des trois classes à une configuration de points clés. | D2 |
| **Classifieur** | Algorithme qui prédit une classe (et éventuellement des probabilités) à partir des features. | D2, D7 |
| **KNN (k plus proches voisins)** | Classifieur non paramétrique : la classe d'un exemple est votée par ses k plus proches voisins dans l'espace normalisé. | D3, D7 |
| **k (nombre de voisins)** | Hyperparamètre du KNN fixant le nombre de voisins consultés ; k = 9 ici. | D7–D8 |
| **Vote pondéré par 1/distance** | Chaque voisin a un poids inversement proportionnel à sa distance : les voisins les plus proches comptent davantage. | D3, D7 |
| **Distance euclidienne** | Distance L2 : racine de la somme des carrés des différences. Elle est utilisée avec le KNN retenu. | D3, D7 |
| **Distance de Manhattan** | Distance L1 : somme des différences absolues. Elle est testée dans la grille de recherche. | D8 |
| **Non paramétrique** | Sans nombre fixe de paramètres appris : le modèle KNN stocke les exemples d'entraînement et sa complexité croît avec les données. | D3, D7 |
| **SVM (Support Vector Machine)** | Classifieur à marge maximale ; avec un noyau RBF, il produit une frontière de décision non linéaire. | D3, D7–D8 |
| **Marge maximale** | Distance entre la frontière et les points d'entraînement les plus proches (vecteurs de support), que le SVM cherche à maximiser. | D3, D7 |
| **Noyau RBF (Radial Basis Function)** | Similarité exponentielle exp(−γ‖x − x'‖²) qui permet au SVM de séparer des classes non linéairement. | D3, D7 |
| **C et γ** | Hyperparamètres du SVM RBF : C = 10 pénalise les erreurs ; γ = 0,001 contrôle la portée de l'influence de chaque exemple (un petit γ donne une frontière plus lisse). | D7–D8 |
| **Frontière de décision** | Surface qui sépare les régions prédites pour chaque classe. | D7 |
| **Probabilités de Platt** | Transformation sigmoïde des scores SVM en probabilités. Elles ne sont pas calibrées ici et doivent être interprétées avec prudence. | D7, D14 |
| **Multiclasse** | Tâche comportant plus de deux classes ; KNN et SVM sont utilisés ici pour 3 classes. | D7 |
| **Compromis biais-variance** | Arbitrage entre un modèle trop simple (biais élevé, sous-apprentissage) et un modèle trop complexe (variance élevée, surapprentissage). | D7 |
| **Surapprentissage (overfitting)** | Modèle qui mémorise le train et généralise mal. Le risque augmente avec un réseau profond sur seulement 335 exemples. | D7 |
| **Réseau profond** | Réseau de neurones à nombreuses couches. Il n'est pas retenu ici à cause du petit effectif, du coût et de l'explicabilité. | D7 |
| **Gradient boosting** | Ensemble d'arbres construits séquentiellement pour corriger les erreurs précédentes. Non retenu dans le périmètre KNN/SVM. | D7 |
| **Explicabilité / interprétabilité** | Capacité à expliquer pourquoi une décision est prise. KNN et SVM sur peu de features sont plus faciles à justifier qu'un réseau profond. | D3, D7 |
| **Modèle par défaut** | Modèle présélectionné dans l'application : le SVM RBF (meilleur F1 macro et meilleure accuracy). Le KNN reste disponible pour comparaison. | D3, D9 |

## 5. Droit, éthique et ingénierie

Les termes de conformité, de sécurité et de qualité qui encadrent l'usage du système et sa reproductibilité.

| Terme | Définition | Diapos |
|---|---|---|
| **RGPD** | Règlement général européen sur la protection des données (2016/679). Il encadre le traitement des données personnelles : finalité, minimisation, sécurité, droits des personnes. | D14 |
| **NIST AI RMF** | Cadre de gestion des risques des systèmes d'intelligence artificielle du NIST (2023). Il aide à documenter les risques et la supervision. | D14 |
| **Consentement** | Accord informé et libre d'une personne pour être filmée ou pour que ses données soient traitées ; nécessaire selon le contexte. | D14 |
| **Minimisation** | Principe de ne collecter que les données strictement nécessaires à la finalité poursuivie. | D14 |
| **Rétention** | Durée de conservation des données. Elle doit être définie et limitée dans le temps. | D14 |
| **Contrôle d'accès** | Limitation des personnes et applications autorisées à accéder aux images, vidéos et résultats. | D14 |
| **Humain dans la boucle** | Une personne garde la décision finale et vérifie les prédictions, surtout lorsqu'elles sont incertaines. | D14 |
| **Aide à la lecture / non-diagnostic** | Le système fournit une indication de posture à titre informatif. Il ne pose pas de diagnostic médical et ne remplace pas un professionnel. | D14 |
| **Test unitaire** | Test automatisé qui vérifie une petite partie du code. Le projet en compte 16. | D13 |
| **Reproductibilité** | Capacité à obtenir les mêmes résultats avec les mêmes données, versions et paramètres. Ici : hachage SHA-256, random_state=42, requirements figés. | D13 |
| **JSON / CSV** | Formats d'échange de données : JSON pour les résultats structurés, CSV pour les tableaux. Ils sont proposés au téléchargement et utilisés par les scripts. | D13 |
| **Traitement local** | Les images et le flux webcam sont traités sur la machine, sans envoi vers un service distant. | D14 |

## 6. Index des termes par diapositive

| Diapo | Titre | Termes à retenir |
|---|---|---|
| D1 | Titre — PoseVision Posture | Sujet 9, estimation de pose, MediaPipe 33 points 3D, One Euro, KNN/SVM, MPII, webcam, CPU |
| D2 | Cahier des charges | Prétraitement, extraction, apprentissage, reconnaissance ; BlazePose, features 99D, validation groupée, Streamlit, OpenCV, BODY_25 |
| D3 | Pourquoi OpenPose, MediaPipe, KNN et SVM ? | OpenPose BODY_25, PAF, Caffe, baseline, 2D/3D, coordonnées monde, API Python, KNN, SVM RBF, marge maximale, noyau RBF, PCA, F1 macro |
| D4 | MPII Human Pose | MPII, standing/sitting, règle géométrique Bras levés, classes, train/test, vidéos, SHA-256, fuite de données |
| D5 | Prétraitement et One Euro | Résolution normalisée, ratio d'aspect, One Euro, f_c, f_min, β, lissage, vote majoritaire, jitter, bruit, trame |
| D6 | MediaPipe Pose : 33 points 3D | BlazePose, model_complexity=1, coordonnées image/monde, bassin, longueur du tronc, visibilité, présence, 99 features, normalisation, latence |
| D7 | Pourquoi KNN et SVM ? | KNN, k, vote pondéré, distance euclidienne, non paramétrique, SVM RBF, C, γ, biais-variance, Platt, réseau profond, gradient boosting, surapprentissage, explicabilité |
| D8 | Protocole sans fuite | StandardScaler, PCA, variance expliquée, plis, StratifiedGroupKFold(5), groupes = vidéos, grille, hyperparamètres, data leakage, test tenu à l'écart, Manhattan |
| D9 | Résultats KNN / SVM | Accuracy, balanced accuracy, F1 macro, IC 95 %, baseline majoritaire, rappel, KNN vs SVM |
| D10 | Analyse des erreurs | Matrice de confusion, étiquette d'activité, repère de sol, occultation, hanches/genoux/chevilles, ratios de hauteur |
| D11 | Choix final du SVM | F1 macro en validation, accuracy en test, rappels par classe, écart, IC 95 %, robustesse |
| D12 | Temps réel | Capture, mode suivi, features, One Euro, SVM, probabilités, squelette, FPS, images/s, OpenCV, Streamlit |
| D13 | Application et reproductibilité | Streamlit, OpenCV, JSON, CSV, tests unitaires, reproductibilité |
| D14 | Limites et éthique | Étiquettes, biais, multi-annotateurs, strates démographiques, calibration, repère de sol, RGPD, NIST AI RMF, consentement, minimisation, rétention, contrôle d'accès, humain dans la boucle |
| D15 | Conclusion | Accuracy, images de test, jitter, MediaPipe, KNN/SVM, MPII, One Euro, webcam, Streamlit, FPS |

## 7. Cinq distinctions à maîtriser

- **Accuracy vs F1 macro** : l'accuracy compte tous les exemples également ; le F1 macro moyenne les F1 des classes sans tenir compte de leur effectif.
- **Normalisation géométrique vs standardisation** : la première centre le squelette sur le bassin et le divise par la longueur du tronc ; la seconde centre et réduit chaque feature par son écart-type.
- **KNN vs SVM** : KNN vote par voisinage sans frontière apprise ; SVM apprend une frontière à marge maximale, non linéaire avec le noyau RBF.
- **Latence vs FPS** : la latence est le temps d'un traitement ; le FPS mesure le nombre de trames traitées par seconde.
- **Validation vs test** : la validation sert à choisir les hyperparamètres ; le test, tenu à l'écart, sert uniquement à l'évaluation finale.

## Références pour approfondir

- MediaPipe Pose (Google AI Edge) : https://ai.google.dev/edge/mediapipe/solutions/vision/pose_landmarker
- OpenPose (CMU) : https://github.com/CMU-Perceptual-Computing-Lab/openpose
- MPII Human Pose : https://www.mpi-inf.mpg.de/departments/computer-vision-and-machine-learning/software-and-datasets/mpii-human-pose-dataset
- scikit-learn — glossaire : https://scikit-learn.org/stable/glossary.html
- Filtre One Euro : Casiez, Roussel et Vogel (CHI 2012).
- RGPD : Règlement (UE) 2016/679 ; NIST AI RMF 1.0 (2023).

---

Document de révision rédigé pour le projet **PoseVision Posture — Sujet 9**, EMSI, 2026–2027.
