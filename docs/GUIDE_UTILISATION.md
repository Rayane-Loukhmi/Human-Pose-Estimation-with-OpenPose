# Guide d'utilisation — PoseVision Posture (Sujet 9)

Ce guide explique **pas à pas** comment installer, lancer et utiliser l'application de reconnaissance de posture :
MediaPipe Pose (33 points 3D) → filtre One Euro → classifieur KNN/SVM → affichage de la posture.

> **Règle la plus importante :** toutes les commandes se lancent depuis le dossier qui contient `README.md`
> et `requirements-sujet9.txt`. Si vous êtes dans un autre dossier, utilisez d'abord `cd` vers la racine du projet.

---

## 1. Ce dont vous avez besoin

| Élément | Recommandation |
|---|---|
| Système | Windows 10/11, Linux ou macOS |
| Python | **3.10 à 3.12** — ce guide utilise **Python 3.12** (testé avec 3.12.9) |
| Espace disque | environ 800 Mo pour l'environnement et les dépendances |
| Réseau | nécessaire pour installer les dépendances ; **pas nécessaire pour utiliser l'application ensuite** |
| Navigateur | Chrome, Edge, Firefox ou équivalent pour l'interface Streamlit |
| Webcam | facultative pour l'interface ; nécessaire pour le script temps réel `webcam_demo.py` |

**Pourquoi Python 3.12 ?** MediaPipe 0.10.21 n'est pas compatible avec Python 3.14. Sur cette machine,
`python` pointe vers Python 3.14 : il faut donc utiliser `py -3.12` sous Windows, ou le Python 3.12 de votre choix.

### Vérifier Python

```powershell
py -3.12 --version
```

Résultat attendu : `Python 3.12.x`.

Si la commande n'existe pas, installez Python 3.12 depuis <https://www.python.org/downloads/release/python-3129/>
en cochant **« Add python.exe to PATH »**, puis rouvrez le terminal.

---

## 2. Récupérer le projet et ouvrir le bon dossier

### Option A — cloner le dépôt GitHub

```powershell
git clone https://github.com/Rayane-Loukhmi/Human-Pose-Estimation-with-OpenPose.git
cd Human-Pose-Estimation-with-OpenPose
```

### Option B — utiliser l'archive de la release

Téléchargez l'archive :
<https://github.com/Rayane-Loukhmi/Human-Pose-Estimation-with-OpenPose/releases/download/v2.4.0/PoseVision_Sujet9_Posture_v2.zip>,
décompressez-la, puis ouvrez un terminal dans le dossier `PoseVision`.

### Vérifier que vous êtes au bon endroit

```powershell
Get-ChildItem
```

Vous devez voir notamment : `README.md`, `requirements-sujet9.txt`, `app`, `src`, `models`, `data`, `scripts`.

---

## 3. Créer un environnement virtuel (recommandé)

Un environnement virtuel isole les dépendances du projet et évite les conflits entre NumPy, MediaPipe et Streamlit.

```powershell
py -3.12 -m venv .venv
```

### Activer l'environnement sous Windows PowerShell

```powershell
.\.venv\Scripts\Activate.ps1
```

Si PowerShell affiche une erreur de stratégie d'exécution, autorisez l'activation **uniquement pour la session
en cours**, puis recommencez :

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Après activation, le début de la ligne doit contenir `(.venv)`. Vérifiez :

```powershell
python --version
```

Le résultat doit être **Python 3.12.x** (et non 3.14).

> Sous cmd, utilisez `.venv\Scripts\activate.bat`. Sous Linux/macOS : `python3.12 -m venv .venv` puis `source .venv/bin/activate`.
> Si l'activation échoue, vous pouvez aussi appeler directement `py -3.12` avant chaque commande à la place de `python`.

---

## 4. Installer les dépendances

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements-sujet9.txt
```

Cela installe MediaPipe, OpenCV, scikit-learn, pandas, Streamlit, pyarrow et les autres bibliothèques.
L'installation peut prendre plusieurs minutes la première fois.

**Ne remplacez pas les versions par des versions plus récentes de NumPy ou pyarrow** : l'ensemble testé est
`mediapipe==0.10.21`, `numpy==1.26.4`, `streamlit==1.42.0`, `pyarrow==18.1.0`. Une combinaison incompatible
provoque des erreurs `DLL load failed` ou `pyarrow requires NumPy 2.0`.

### Vérifier l'installation

```powershell
python -c "import mediapipe, cv2, sklearn, numpy; print(mediapipe.__version__, cv2.__version__, sklearn.__version__, numpy.__version__)"
```

Résultat attendu : `0.10.21 4.11.0 1.6.1 1.26.4`.

Vous pouvez maintenant exécuter les tests :

```powershell
python -m unittest discover -s tests -v
```

Résultat attendu : **16 tests exécutés**, avec `OK` (un test OpenPose est ignoré si les poids de la version 1
ne sont pas téléchargés). Le test MediaPipe peut afficher des journaux techniques (TFLite, XNNPACK) :
c'est normal. Les tests vérifient aussi le moteur OpenPose de la version 1 ; le modèle OpenPose n'est pas
nécessaire pour l'application Sujet 9.

---

## 5. Lancer l'application Streamlit (utilisation normale)

```powershell
python -m streamlit run app/posture_app.py
```

Le terminal affiche deux adresses, en général :

- Local URL : **http://localhost:8501**
- Network URL : une adresse `http://192.168.x.x:8501`

Ouvrez l'adresse locale dans votre navigateur. **Laissez le terminal ouvert** pendant toute la durée d'utilisation :
il exécute le serveur. Pour arrêter proprement l'application, revenez dans le terminal et faites `Ctrl+C`.

Au tout premier lancement, Streamlit peut demander un e-mail : vous pouvez laisser vide et appuyer sur Entrée.

### Si le port 8501 est déjà utilisé

```powershell
python -m streamlit run app/posture_app.py --server.port 8502
```

Puis ouvrez **http://localhost:8502**.

### Si Streamlit n'est pas reconnu

Utilisez toujours la forme `python -m streamlit ...` (celle utilisée dans ce guide) : elle fonctionne même si
le dossier `.venv\Scripts` n'est pas dans le `PATH`.

---

## 6. Utiliser l'application, onglet par onglet

L'application comporte quatre onglets. Le premier sert à reconnaître une posture ; les trois autres servent
à comprendre et vérifier les résultats.

### Réglages de la barre latérale (communs à tous les onglets)

1. **Classifieur entraîné** : laissez **SVM RBF** (meilleur F1 macro, modèle par défaut). Choisissez
   **KNN — k = 9, distance** pour comparer ; le KNN est un peu moins précis.
2. **Confiance de détection MediaPipe** : 0,50 par défaut. Montez à 0,65–0,75 si l'application détecte
   du bruit (objets, personnes en arrière-plan) ; baissez à 0,35–0,45 si la personne est petite ou peu contrastée.
3. **Activer One Euro (vidéo)** : coché par défaut. Utile pour une vidéo ou une webcam ; sans effet sur une image seule.
4. **Fréquence de coupure min.** et **Réactivité β** : laissez 1,0 et 0,35. Augmentez β si la posture
   change lentement à l'écran ; augmentez la fréquence de coupure si elle semble trop retardée.

### Onglet 1 — « Reconnaissance de posture »

Choisissez d'abord une **source** parmi les quatre boutons.

#### A. Exemple MPII (le plus simple pour commencer)

1. Cliquez sur **Exemple MPII**.
2. Dans la liste, choisissez une image, par exemple **Bras levés — 054802150.jpg**.
3. L'application affiche automatiquement :
   - l'image avec les 33 points et la posture reconnue ;
   - la **posture prédite** et sa **confiance** ;
   - la **latence d'extraction** MediaPipe et la visibilité moyenne ;
   - le graphique des probabilités des trois classes ;
   - des angles de coudes, genoux et des indications sur les poignets ;
   - la table des 33 points (dans « Table des 33 points MediaPipe »).
4. Vous pouvez télécharger le résultat en **JSON**.

Les 9 exemples sont des images MPII de validation correctement classées par le SVM ; ils servent à vérifier
que la chaîne fonctionne. Ils ne constituent pas un test de généralisation.

#### B. Téléverser une image

1. Cliquez sur **Téléverser une image**.
2. Déposez ou sélectionnez un fichier **JPG, PNG ou WEBP**.
3. Pour de meilleurs résultats :
   - une **seule personne principale**, bien visible ;
   - si possible le **corps entier** (des genoux/chevilles visibles aident à distinguer assis et debout) ;
   - une lumière suffisante, de face ou de trois quarts, sans contre-jour ;
   - évitez les foules, les personnes très petites et les tenues qui masquent complètement les membres.
4. L'image est traitée **localement** ; aucune image n'est envoyée sur Internet.
5. Si le message « Aucune pose MediaPipe détectée » apparaît, baissez la confiance de détection à 0,35–0,45,
   recadrez sur la personne ou utilisez une image de meilleure qualité.

#### C. Webcam (photo)

1. Cliquez sur **Webcam (photo)**.
2. Autorisez le navigateur à accéder à la caméra si une demande s'affiche.
3. Prenez la photo. La posture est reconnue sur cette image unique.
4. Pour un **flux continu**, n'utilisez pas cette option : lancez plutôt le script OpenCV décrit à la section 7.

#### D. Vidéo (fichier)

1. Cliquez sur **Vidéo (fichier)**.
2. Sélectionnez une vidéo **MP4, AVI, MOV ou MKV**. Commencez par une séquence courte (5–15 s).
3. L'application analyse une trame sur `N` (au maximum 140 échantillons) avec MediaPipe + One Euro + SVM.
4. À la fin, vous obtenez :
   - le pourcentage de trames avec une pose détectée ;
   - le débit de traitement en images/s ;
   - la posture dominante ;
   - la dernière trame annotée ;
   - la répartition des postures et la confiance au fil du temps ;
   - un **CSV** des prédictions à télécharger.
5. Les vidéos longues sont échantillonnées pour rester fluides. Le test de démonstration livré est
   `outputs/videos/demo_posture.mp4` (72 trames, 3 postures). Pour un test temps réel image par image,
   utilisez le script webcam avec `--source`.

### Onglet 2 — « Données & modèles »

Vous y trouvez :

- l'accuracy, le F1 macro et l'intervalle de confiance du SVM sur les **78 images de test** ;
- l'accuracy du KNN (66,7 %) et la baseline majoritaire (28,2 %) ;
- les définitions des trois classes et les compteurs de données ;
- les matrices de confusion, la comparaison des modèles, la projection PCA et les exemples MPII ;
- la table des prédictions de test (dépliable).

À retenir : **le SVM est le modèle par défaut** ; la classe **Assis** est la plus difficile
(rappel 54,5 %), les **Bras levés** sont les mieux reconnus (rappel 85,7 %).

### Onglet 3 — « Lissage & temps réel »

Vous y trouvez :

- la réduction du sautillement par One Euro (**−76,5 %** sur une séquence MPII perturbée) ;
- le nombre de changements de classe avant/après lissage (2 → 0) ;
- la courbe du sautillement ;
- la vidéo de démonstration `demo_posture.mp4` ;
- les commandes pour lancer la webcam.

### Onglet 4 — « Méthode & OpenPose »

Il rappelle les quatre phases du sujet, la place d'OpenPose BODY_25 (version 1) et les limites.
Aucune action n'y est nécessaire.

---

## 7. Reconnaissance webcam temps réel (script OpenCV)

C'est la façon prévue pour un **flux continu**. Fermez Streamlit ou laissez-le ouvert : les deux peuvent
cohabiter si la webcam n'est pas utilisée simultanément. Fermez les applications qui utilisent déjà la caméra
(Teams, Zoom, navigateur avec un appel vidéo).

### Lancer la webcam

```powershell
python scripts/webcam_demo.py
```

Une fenêtre s'ouvre. Elle affiche :

- le squelette à 33 points (couleurs différentes pour les côtés gauche/droite et l'axe central) ;
- le libellé de posture en haut à gauche, par exemple `Bras leves | 97 %` ;
- une estimation des images par seconde en haut à droite.

**Commandes dans la fenêtre :** appuyez sur `q` ou `Échap` pour quitter.

### Options utiles

| Objectif | Commande |
|---|---|
| Utiliser le KNN | `python scripts/webcam_demo.py --model knn` |
| Utiliser une autre caméra | `python scripts/webcam_demo.py --source 1` |
| Tester sans webcam sur une vidéo | `python scripts/webcam_demo.py --source outputs/videos/demo_posture.mp4` |
| Enregistrer la vidéo annotée | `python scripts/webcam_demo.py --output outputs/videos/ma_session.mp4` |
| Désactiver le lissage | `python scripts/webcam_demo.py --no-smooth` |
| Traiter sans afficher de fenêtre | `python scripts/webcam_demo.py --source outputs/videos/demo_posture.mp4 --no-display` |
| Limiter à 30 secondes (environ) | `python scripts/webcam_demo.py --max-frames 900` |
| Afficher l'aide | `python scripts/webcam_demo.py --help` |

Le paramètre `--source` accepte un index de caméra (`0`, `1`, …) ou un chemin de fichier vidéo.
Le script traite les images en mode suivi MediaPipe, applique One Euro et un vote majoritaire sur sept prédictions.

### Si la webcam ne s'ouvre pas

1. Vérifiez les autorisations : **Paramètres Windows → Confidentialité et sécurité → Caméra**, puis autorisez
   les applications de bureau.
2. Fermez Teams, Zoom, le navigateur ou toute autre application utilisant la caméra.
3. Essayez un autre index : `--source 1`.
4. Testez la chaîne sans caméra :
   ```powershell
   python scripts/webcam_demo.py --source outputs/videos/demo_posture.mp4 --no-display
   ```
   Cette commande doit afficher un résumé JSON avec `frames_processed = 72`.

---

## 8. Bien placer la caméra pour obtenir de bonnes prédictions

La qualité de la posture dépend d'abord de la qualité de la pose détectée. Placez-vous :

- à **1,5 à 3 mètres** de la caméra ;
- avec le **corps entier** dans le cadre, tête et pieds visibles ;
- **debout ou assis de face**, légèrement de trois quarts si possible ;
- avec une lumière sur vous, **pas derrière vous** (évitez les fenêtres en contre-jour) ;
- seul dans le cadre pour limitar les ambiguïtés ;
- sans masquer vos épaules, hanches et genoux par un bureau ou un vêtement ample.

**Interprétation :** « Debout », « Assis » et « Bras levés » sont des estimations apprises sur les définitions
opérationnelles de MPII. Le modèle confond parfois **assis et debout**, surtout si le bas du corps est masqué
ou si la personne est cadrée au buste. La confiance affichée n'est pas une probabilité calibrée : elle sert
à trier les cas, pas à décider seul. Le système est une **aide à la lecture**, jamais un diagnostic médical.

---

## 9. Arrêter, relancer et mettre à jour

### Arrêter

- Streamlit : `Ctrl+C` dans le terminal qui l'a lancé.
- Webcam : `q` ou `Échap` dans la fenêtre.

### Relancer plus tard

```powershell
cd Human-Pose-Estimation-with-OpenPose    # si nécessaire
.\.venv\Scripts\Activate.ps1
python -m streamlit run app/posture_app.py
```

Il n'est pas nécessaire de réinstaller les dépendances ni de relancer l'entraînement.

### Mettre à jour depuis GitHub

```powershell
git pull origin main
```

Si des dépendances ont changé, relancez `python -m pip install -r requirements-sujet9.txt`.

---

## 10. Reproduire l'entraînement (facultatif)

Le dépôt contient déjà les modèles `models/posture_svm.joblib` et `models/posture_knn.joblib`.
Vous n'avez besoin de cette section que pour **refaire l'expérience** ou modifier les classes.

Les images MPII brutes ne sont pas versionnées dans Git. Le premier script les télécharge depuis les sources
indiquées dans `data/README.md` : prévoyez du réseau et plusieurs centaines de mégaoctets.

```powershell
# 1. Télécharger les annotations et les 450 images MPII sélectionnées
python scripts/prepare_mpii_subset.py

# 2. Extraire les 33 points MediaPipe et construire les 99 features
python scripts/extract_posture_features.py

# 3. Réentraîner KNN et SVM, recalculer les métriques et remplacer les modèles
python scripts/train_posture_classifier.py

# 4. Recalculer l'évaluation du lissage One Euro
python scripts/evaluate_temporal_filter.py

# 5. Régénérer figures, exemples et vidéo de démonstration
python scripts/make_posture_figures.py
```

Conservez une copie de `models/` avant de réentraîner si vous voulez pouvoir revenir aux modèles livrés.
Les résultats de référence sont : SVM accuracy 73,1 %, F1 macro 71,8 % ; KNN accuracy 66,7 %.
Un réentraînement ne donnera exactement les mêmes valeurs que si vous utilisez les mêmes versions de
bibliothèques et les mêmes données.

---

## 11. Dépannage rapide

| Message / problème | Cause probable | Solution |
|---|---|---|
| `No module named mediapipe` | mauvais interpréteur (Python 3.14) ou environnement non activé | activer `.venv`, vérifier `python --version`, réinstaller `requirements-sujet9.txt` |
| `DLL load failed while importing _framework_bindings` | conflit de bibliothèques, souvent pyarrow/NumPy | recréer un venv Python 3.12 propre et installer exactement `requirements-sujet9.txt` |
| `pyarrow requires NumPy 2.0` | pyarrow trop récent avec NumPy 1.26 | `python -m pip install pyarrow==18.1.0 numpy==1.26.4` dans le venv |
| `streamlit` non reconnu | scripts du venv absents du PATH | utiliser `python -m streamlit run app/posture_app.py` |
| port 8501 déjà utilisé | une autre instance Streamlit tourne | `python -m streamlit run app/posture_app.py --server.port 8502` |
| impossible d'activer `.venv` dans PowerShell | stratégie d'exécution | `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`, puis réessayer |
| aucune pose détectée sur une image | personne trop petite, masquée ou confiance trop haute | baisser le seuil à 0,35–0,45, recadrer, améliorer l'éclairage |
| la webcam ne s'ouvre pas | caméra utilisée ailleurs ou accès refusé | fermer les autres applications, autoriser la caméra, essayer `--source 1` |
| « Exemples MPII absents » dans Streamlit | images d'exemple non téléchargées | exécuter `python scripts/prepare_mpii_subset.py`, puis `python scripts/make_posture_figures.py`, ou téléverser une image |
| la prédiction hésite entre assis et debout | limite connue du modèle | cadrer le corps entier, éviter les bureaux qui masquent les jambes ; utiliser SVM ; ne pas surinterpréter |
| la vidéo est lente dans Streamlit | vidéo longue et CPU | utiliser une séquence de 5–15 s ou le script `--source` en local |

---

## 12. Personnaliser la page de garde et les documents

Les noms des étudiants, de l'enseignant et l'e-mail sont des espaces réservés dans `project_config.json`.
Modifiez ce fichier, puis, si vous devez régénérer le rapport et la soutenance Sujet 9 :

```powershell
python scripts/build_report_subject9.py
python scripts/build_slides_subject9.py
```

La table des matières du rapport est paginée en deux passes (voir le README, section « Reproduire »).
Les documents actuels sont déjà fournis dans `rapport/` et `presentation/`.

---

## 13. Confidentialité et limites à garder en tête

- Les images importées dans Streamlit et la webcam du script restent **locales** : le projet n'appelle aucun service distant.
- Informez les personnes filmées et obtenez leur consentement lorsque c'est nécessaire.
- Ne conservez pas les vidéos ou captures au-delà de la finalité prévue ; supprimez les fichiers exportés si vous n'en avez plus besoin.
- N'utilisez pas ce système pour identifier des personnes, porter un diagnostic médical ou prendre une décision automatisée sur quelqu'un.
- Les résultats sont ceux d'un projet académique : 78 images de test, étiquettes issues d'activités MPII, aucune évaluation sur webcam réelle annotée.

---

## 14. Aide-mémoire : les commandes essentielles

```powershell
# Installation (une seule fois)
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-sujet9.txt

# Vérifier
python -m unittest discover -s tests -v

# Lancer l'interface
python -m streamlit run app/posture_app.py

# Webcam temps réel
python scripts/webcam_demo.py

# Tester la chaîne sans caméra
python scripts/webcam_demo.py --source outputs/videos/demo_posture.mp4 --no-display

# Aide du script webcam
python scripts/webcam_demo.py --help
```

Pour toute question sur les résultats, les classes ou les limites, consultez le
[rapport Sujet 9](../rapport/Rapport_Sujet9_Posture.pdf), le
[glossaire technique](../docs/Glossaire_Technique_Soutenance_15slides.pdf), le
[guide pédagogique de la plateforme](../docs/Comprendre_Plateforme_Streamlit_PoseVision.pdf) et le [README](../README.md).
