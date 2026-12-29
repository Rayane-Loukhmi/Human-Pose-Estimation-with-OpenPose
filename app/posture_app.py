"""Interface Sujet 9 — de la pose MediaPipe à la reconnaissance de posture.

Lancement (Python 3.12 recommandé) :
    streamlit run app/posture_app.py
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np
import streamlit as st
import mediapipe as mp  # noqa: F401  — importer avant pandas/pyarrow (conflit DLL Windows)
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.pose_mediapipe import Pose33Extractor, draw_pose33  # noqa: E402
from src.posture_features import engineered_geometry, normalize_world_landmarks  # noqa: E402
from src.posture_model import PostureClassifier  # noqa: E402
from src.realtime import PostureSession  # noqa: E402

st.set_page_config(page_title="PoseVision Posture — Sujet 9", page_icon="◉", layout="wide", initial_sidebar_state="expanded")

INK, CORAL, TEAL, GOLD, PAPER, MUTED = "#132238", "#E76F51", "#147D8C", "#E3A72F", "#FAF7F0", "#66706B"
CLASS_FR = {"debout": "Debout", "assis": "Assis", "bras_leves": "Bras levés"}
CLASS_COLORS = {"debout": TEAL, "assis": GOLD, "bras_leves": CORAL}

st.markdown(
    f"""
    <style>
    .stApp {{ background: linear-gradient(180deg, #FAF7F0 0%, #F1ECE2 100%); color: {INK}; }}
    [data-testid="stSidebar"] {{ background: #132238; }}
    [data-testid="stSidebar"] * {{ color: #F7F3E9; }}
    .block-container {{ max-width: 1440px; padding-top: 1.9rem; padding-bottom: 2.8rem; }}
    h1, h2, h3 {{ font-family: Georgia, 'Times New Roman', serif; color: {INK}; letter-spacing: -0.02em; }}
    .hero {{ background: linear-gradient(125deg, #132238 0%, #1C3652 60%, #22556A 100%); border-radius: 22px;
             padding: 2.0rem 2.4rem 1.8rem 2.4rem; color: #F7F3E9; margin-bottom: 1.2rem;
             box-shadow: 0 18px 44px rgba(19,34,56,.22); position: relative; overflow: hidden; }}
    .hero:after {{ content: ""; position: absolute; width: 300px; height: 300px; right: -85px; top: -125px;
                  border-radius: 50%; border: 44px solid rgba(231,111,81,.22); }}
    .hero .eyebrow {{ color: #F4C7A8; text-transform: uppercase; letter-spacing: .14em; font-size: .72rem; font-weight: 700; }}
    .hero h1 {{ color: #FFF9EF; font-size: 2.65rem; margin: .32rem 0 .42rem 0; line-height: 1.03; }}
    .hero p {{ color: #DCE5E7; font-size: 1rem; max-width: 900px; margin: 0; }}
    .pill {{ display: inline-block; background: rgba(255,255,255,.10); border: 1px solid rgba(255,255,255,.22);
             padding: .22rem .68rem; border-radius: 999px; font-size: .76rem; margin: .62rem .35rem 0 0; }}
    .card {{ background: #FFFCF6; border: 1px solid #E3D9C8; border-top: 4px solid {CORAL};
             border-radius: 14px; padding: .9rem 1rem .8rem 1rem; min-height: 104px; margin-bottom: .55rem; }}
    .card .value {{ font-family: Georgia, serif; font-size: 1.75rem; color: {INK}; line-height: 1.05; }}
    .card .label {{ text-transform: uppercase; font-size: .66rem; letter-spacing: .12em; color: #6B756F; margin-top: .4rem; font-weight: 700; }}
    .card .sub {{ font-size: .78rem; color: #8B725A; margin-top: .2rem; }}
    .callout {{ background: #FFF2E8; border-left: 4px solid {CORAL}; padding: .85rem 1rem; border-radius: 0 12px 12px 0; font-size: .9rem; margin: .65rem 0; }}
    .tealbox {{ background: #EAF4F4; border-left: 4px solid {TEAL}; padding: .85rem 1rem; border-radius: 0 12px 12px 0; font-size: .9rem; margin: .65rem 0; }}
    .stepbox {{ background: rgba(255,255,255,.65); border: 1px solid #E3D9C8; border-radius: 14px; padding: .9rem 1rem; min-height: 168px; }}
    .stepbox .num {{ color: {CORAL}; font-family: Georgia, serif; font-size: 1.9rem; font-weight: 700; line-height: 1; }}
    .stepbox .ttl {{ font-weight: 700; margin: .35rem 0 .3rem 0; font-size: 1rem; }}
    .stepbox .txt {{ color: {MUTED}; font-size: .86rem; line-height: 1.35; }}
    .stTabs [data-baseweb="tab-list"] {{ gap: .3rem; }}
    .stTabs [data-baseweb="tab"] {{ background: rgba(255,255,255,.5); border-radius: 10px 10px 0 0; padding: .55rem .95rem; }}
    .stTabs [aria-selected="true"] {{ background: #132238 !important; color: #FFF6E8 !important; }}
    footer {{ visibility: hidden; }}
    </style>
    """,
    unsafe_allow_html=True,
)


def card(value: str, label: str, sub: str = "", accent: str = CORAL) -> None:
    st.markdown(
        f'<div class="card" style="border-top-color:{accent}"><div class="value">{value}</div>'
        f'<div class="label">{label}</div><div class="sub">{sub}</div></div>',
        unsafe_allow_html=True,
    )


@st.cache_data(show_spinner=False)
def load_json(relative_path: str):
    return json.loads((ROOT / relative_path).read_text(encoding="utf-8"))


@st.cache_data(show_spinner=False)
def load_csv(relative_path: str) -> pd.DataFrame:
    return pd.read_csv(ROOT / relative_path)


@st.cache_resource(show_spinner=False)
def static_extractor(confidence: float) -> Pose33Extractor:
    return Pose33Extractor(static_image_mode=True, model_complexity=1, min_detection_confidence=float(confidence), max_width=960, max_height=720)


@st.cache_resource(show_spinner=False)
def classifier(model_key: str) -> PostureClassifier:
    return PostureClassifier(model_key=model_key, models_dir=ROOT / "models")


def decode_upload(uploaded) -> np.ndarray | None:
    try:
        return cv2.imdecode(np.frombuffer(uploaded.getvalue(), np.uint8), cv2.IMREAD_COLOR)
    except Exception:
        return None


def analyze_static(image: np.ndarray, model_key: str, confidence: float):
    extractor = static_extractor(confidence)
    clf = classifier(model_key)
    pose = extractor.process(image)
    if not pose.detected:
        return pose, None, None
    features = normalize_world_landmarks(pose.world_landmarks)
    prediction = clf.predict(features)
    annotated = draw_pose33(image, pose, label=prediction.label_fr, confidence=prediction.confidence)
    return pose, prediction, annotated


st.markdown(
    """
    <div class="hero">
      <div class="eyebrow">Sujet 9 · Human Pose Estimation with OpenPose (Image / Vidéo)</div>
      <h1>De la pose à la posture</h1>
      <p><b>MediaPipe Pose (BlazePose) · 33 points 3D · KNN / SVM · webcam temps réel.</b>
      Prétraitement et lissage temporel, extraction géométrique, apprentissage supervisé sur MPII,
      puis reconnaissance de posture en direct.</p>
      <span class="pill">33 points 3D</span><span class="pill">MPII Human Pose</span>
      <span class="pill">KNN · SVM</span><span class="pill">One Euro</span><span class="pill">CPU</span>
    </div>
    """,
    unsafe_allow_html=True,
)

metrics = load_json("outputs/posture/metrics.json")
temporal = load_json("outputs/posture/temporal_filter.json")
extraction = load_json("outputs/posture/extraction_summary.json")
test_predictions = load_csv("outputs/posture/test_predictions.csv")

with st.sidebar:
    st.markdown("## ◉ PoseVision")
    st.caption("Sujet 9 · Pose → posture")
    st.markdown("---")
    st.markdown("### Modèle de posture")
    model_key = st.radio(
        "Classifieur entraîné",
        options=["svm", "knn"],
        format_func=lambda x: "SVM RBF — meilleur F1" if x == "svm" else "KNN — k = 9, distance",
        index=0,
    )
    confidence_threshold = st.slider("Confiance de détection MediaPipe", 0.30, 0.90, 0.50, 0.05)
    st.markdown("---")
    st.markdown("### Lissage temporel")
    smooth = st.checkbox("Activer One Euro (vidéo)", value=True)
    min_cutoff = st.slider("Fréquence de coupure min.", 0.3, 3.0, 1.0, 0.1, disabled=not smooth)
    beta = st.slider("Réactivité β", 0.05, 1.5, 0.35, 0.05, disabled=not smooth)
    st.markdown("---")
    st.success("MediaPipe Pose + KNN/SVM prêts")
    st.caption(
        "Webcam temps réel en plein écran :\n\n`python scripts/webcam_demo.py`\n\n"
        "La webcam de Streamlit permet une photo ; le script OpenCV assure le flux continu."
    )
    st.caption("Usage académique. Les postures sont des estimations, pas un diagnostic.")

tab_live, tab_results, tab_temporal, tab_method = st.tabs(
    ["Reconnaissance de posture", "Données & modèles", "Lissage & temps réel", "Méthode & OpenPose"]
)

with tab_live:
    st.markdown("### Tester une posture")
    source = st.radio(
        "Source", ["Exemple MPII", "Téléverser une image", "Webcam (photo)", "Vidéo (fichier)"],
        horizontal=True, label_visibility="collapsed",
    )
    image = None
    source_name = "exemple"
    caption = ""
    if source == "Exemple MPII":
        examples_path = ROOT / "data" / "mpii" / "examples.csv"
        examples = pd.read_csv(examples_path) if examples_path.exists() else pd.DataFrame()
        if len(examples) == 0:
            st.info("Exemples MPII absents. Exécutez `python scripts/make_posture_figures.py` ou téléversez une image.")
        else:
            examples = examples.assign(label_fr=examples["label"].map(CLASS_FR)).sort_values(["label_fr", "image"])
            choice = st.selectbox(
                "Exemple MPII (validation, correctement classé par SVM)",
                examples.index.tolist(),
                format_func=lambda i: f"{CLASS_FR.get(examples.loc[i, 'label'], examples.loc[i, 'label'])} — {examples.loc[i, 'image']}",
            )
            row = examples.loc[choice]
            image = cv2.imread(str(ROOT / "data" / "mpii" / "examples" / row["image"]))
            source_name = Path(row["image"]).stem
            caption = f"Classe de référence MPII : {CLASS_FR.get(row['label'], row['label'])} · activité : {row['activity']}."
    elif source == "Téléverser une image":
        uploaded = st.file_uploader("Image JPG, PNG ou WEBP", type=["jpg", "jpeg", "png", "webp"], key="posture_image")
        if uploaded is not None:
            image = decode_upload(uploaded)
            source_name = Path(uploaded.name).stem
            caption = "Image téléversée — traitée localement."
    elif source == "Webcam (photo)":
        captured = st.camera_input("Prendre une photo avec la webcam")
        if captured is not None:
            image = decode_upload(captured)
            source_name = "webcam"
            caption = "Photo webcam. Pour un flux continu, utilisez scripts/webcam_demo.py."
        else:
            st.markdown(
                '<div class="tealbox"><b>Temps réel continu.</b> Dans un terminal, à la racine du projet : '
                '<code>python scripts/webcam_demo.py</code>. La fenêtre affiche le squelette, la posture '
                'lissée et les FPS ; <code>q</code> permet de quitter.</div>', unsafe_allow_html=True)
    else:
        video = st.file_uploader("Vidéo MP4, AVI ou MOV", type=["mp4", "avi", "mov", "mkv"], key="posture_video")
        if video is not None:
            suffix = Path(video.name).suffix or ".mp4"
            tmp_path = None
            try:
                with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as handle:
                    handle.write(video.getvalue())
                    tmp_path = Path(handle.name)
                cap = cv2.VideoCapture(str(tmp_path))
                if not cap.isOpened():
                    st.error("Impossible de lire cette vidéo avec OpenCV.")
                else:
                    fps = cap.get(cv2.CAP_PROP_FPS) or 20.0
                    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
                    step = max(1, total // 140) if total > 0 else 1
                    session = PostureSession(
                        model_key=model_key, smooth=smooth, min_cutoff=min_cutoff, beta=beta,
                        min_detection_confidence=confidence_threshold,
                    )
                    records, n_frames, last_annotated, source_fps = [], 0, None, []
                    progress = st.progress(0.0, text="Analyse de la vidéo…")
                    while True:
                        ok, frame = cap.read()
                        if not ok:
                            break
                        if n_frames % step == 0:
                            timestamp = n_frames / max(fps, 1.0)
                            rec = session.process(frame, timestamp)
                            annotated = rec.pop("frame")
                            records.append({"temps_s": round(timestamp, 2), **{k: v for k, v in rec.items() if k != "probabilities"},
                                            **{f"p_{cls}": v for cls, v in rec.get("probabilities", {}).items()}})
                            last_annotated = annotated
                            source_fps.append(1000.0 / max(rec["pose_latency_ms"], 1.0))
                            if total > 0:
                                progress.progress(min(1.0, n_frames / total), text="Analyse de la vidéo…")
                        n_frames += 1
                    cap.release()
                    session.close()
                    progress.empty()
                    if records:
                        df = pd.DataFrame(records)
                        detected = df[df["detected"] == True]  # noqa: E712
                        st.markdown(f"### Résultat sur la vidéo — {len(records)} images analysées (1 sur {step})")
                        c1, c2, c3 = st.columns(3)
                        with c1:
                            card(f"{len(df) / max(len(df), 1) * 0 + detected['detected'].sum() / max(len(df), 1) * 100 if len(df) else 0:.0f} %".replace(",", ","), "Trames avec pose", f"{len(df)} échantillons")
                        with c2:
                            card(f"{np.mean(source_fps):.0f} fps" if source_fps else "—", "Débit de traitement", "MediaPipe + SVM sur CPU")
                        with c3:
                            top_label = detected["label"].dropna().mode().iloc[0] if len(detected["label"].dropna()) else "—"
                            card(CLASS_FR.get(top_label, top_label), "Posture dominante", f"Modèle {model_key.upper()} · lissage {'activé' if smooth else 'désactivé'}")
                        if last_annotated is not None:
                            st.image(cv2.cvtColor(last_annotated, cv2.COLOR_BGR2RGB), caption="Dernière trame analysée.", use_container_width=True)
                        class_counts = detected["label"].map(CLASS_FR).value_counts()
                        chart_cols = st.columns([1, 1.25])
                        with chart_cols[0]:
                            st.markdown("**Répartition des postures reconnues**")
                            st.bar_chart(class_counts)
                        with chart_cols[1]:
                            st.markdown("**Confiance de la classe prédite au fil du temps**")
                            if "confidence" in df.columns:
                                st.line_chart(df.set_index("temps_s")[["confidence"]].dropna())
                        st.download_button("Télécharger les prédictions (CSV)", df.to_csv(index=False).encode("utf-8"),
                                           file_name=f"posture_{source_name}.csv", mime="text/csv")
            finally:
                if tmp_path is not None and tmp_path.exists():
                    tmp_path.unlink(missing_ok=True)

    if image is not None and source != "Vidéo (fichier)":
        pose, prediction, annotated = analyze_static(image, model_key, confidence_threshold)
        if not pose.detected or prediction is None or annotated is None:
            st.warning("Aucune pose MediaPipe détectée. Essayez une image plus nette, une personne plus grande ou baissez la confiance de détection.")
            st.image(cv2.cvtColor(image, cv2.COLOR_BGR2RGB), caption=caption, use_container_width=True)
        else:
            col_left, col_right = st.columns([1.05, 0.95], gap="large")
            with col_left:
                st.image(cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB), caption=caption or "Pose et posture estimées.", use_container_width=True)
            with col_right:
                st.markdown("### Lecture du résultat")
                k1, k2 = st.columns(2)
                with k1:
                    card(prediction.label_fr, "Posture reconnue", f"confiance {prediction.confidence * 100:.1f} %", CLASS_COLORS[prediction.label])
                with k2:
                    card(f"{pose.latency_ms:.0f} ms", "Extraction des 33 points", f"visibilité moyenne {pose.mean_visibility * 100:.0f} %", TEAL)
                probs = prediction.probabilities
                st.markdown("#### Probabilités des classes")
                st.bar_chart(pd.DataFrame({"probabilité": [probs[c] for c in ["debout", "assis", "bras_leves"]]},
                                          index=[CLASS_FR[c] for c in ["debout", "assis", "bras_leves"]]))
                geo = engineered_geometry(normalize_world_landmarks(pose.world_landmarks))
                g1, g2, g3 = st.columns(3)
                with g1:
                    card(f"{geo['elbow_left_deg']:.0f}° / {geo['elbow_right_deg']:.0f}°", "Coudes G / D", "angle 3D normalisé")
                with g2:
                    card(f"{geo['knee_left_deg']:.0f}° / {geo['knee_right_deg']:.0f}°", "Genoux G / D", "aide à la lecture")
                with g3:
                    card("Oui" if geo["wrists_above_head"] > 0.5 else "Non", "Poignets au-dessus de la tête", "règle géométrique simple")
                payload = {
                    "source": source_name, "prediction": prediction.to_dict(), "pose": pose.to_dict(),
                    "geometry": geo, "model_key": model_key,
                }
                st.download_button("Télécharger le résultat JSON", json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8"),
                                   file_name=f"posture_{source_name}.json", mime="application/json")
                with st.expander("Table des 33 points MediaPipe"):
                    from src.pose_mediapipe import LANDMARK_NAMES
                    table = pd.DataFrame([
                        {"id": i, "point": LANDMARK_NAMES[i], "x": round(float(pose.image_landmarks[i, 0]), 3),
                         "y": round(float(pose.image_landmarks[i, 1]), 3), "z": round(float(pose.world_landmarks[i, 2]), 3),
                         "visibilité": round(float(pose.image_landmarks[i, 3]), 3)}
                        for i in range(33)
                    ])
                    st.dataframe(table, hide_index=True, use_container_width=True)
                st.markdown(
                    '<div class="callout">La classe dépend de la configuration géométrique apprise sur MPII. '
                    'Une prédiction fausse peut venir de la détection MediaPipe, du cadrage ou de la confusion '
                    'entre « assis » et « debout ». La confiance n’est pas une garantie.</div>', unsafe_allow_html=True)

with tab_results:
    st.markdown("### Données MPII et modèles entraînés")
    svm = metrics["metrics"]["svm"]; knn = metrics["metrics"]["knn"]
    c = st.columns(4)
    with c[0]:
        card(f"{svm['accuracy'] * 100:.1f} %", "Accuracy SVM", f"IC 95 % : {svm['accuracy_ic95'][0] * 100:.1f}–{svm['accuracy_ic95'][1] * 100:.1f} %", TEAL)
    with c[1]:
        card(f"{svm['macro_f1'] * 100:.1f} %", "F1 macro SVM", f"KNN : {knn['macro_f1'] * 100:.1f} %", CORAL)
    with c[2]:
        card(str(extraction["detected"]), "poses extraites", f"sur {extraction['images_processed']} images MPII", GOLD)
    with c[3]:
        card(f"{extraction['latency_ms']['mediane']:.0f} ms", "extraction médiane", "MediaPipe Pose · CPU", INK)
    st.caption(
        "Échantillon MPII : 360 images d'entraînement (120 par classe) et 90 images de test (30 par classe), "
        "réparties par vidéos sources disjointes. Après détection MediaPipe : 335 images d'entraînement et 78 de test."
    )
    left, right = st.columns([1, 1], gap="large")
    with left:
        st.markdown("#### Définition des classes")
        st.markdown(
            "- **Debout** — activité MPII contenant « standing ».\n"
            "- **Assis** — activité MPII contenant « sitting ».\n"
            "- **Bras levés** — les deux poignets sont au-dessus des épaules et du cou dans l'annotation MPII."
        )
        st.dataframe(pd.DataFrame([
            {"Classe": CLASS_FR[c], "Précision": svm["par_classe"][c]["precision"], "Rappel": svm["par_classe"][c]["rappel"], "F1": svm["par_classe"][c]["f1"], "Test": svm["par_classe"][c]["support"]}
            for c in ["debout", "assis", "bras_leves"]
        ]), hide_index=True, use_container_width=True)
        st.markdown(
            '<div class="tealbox"><b>Protocole.</b> PCA à 95 % de variance, validation croisée '
            'StratifiedGroupKFold(5) groupée par vidéo, puis évaluation unique sur 78 images de test issues de 43 vidéos jamais vues. '
            'Aucune image de test n’a servi au réglage des hyperparamètres.</div>', unsafe_allow_html=True)
    with right:
        p = ROOT / "outputs" / "posture" / "confusion_matrices.png"
        if p.exists():
            st.image(str(p), caption="Matrices de confusion — KNN et SVM sur le test.", use_container_width=True)
    for filename, title in (
        ("model_comparison.png", "Comparaison KNN / SVM / baseline"),
        ("feature_pca.png", "Projection PCA des configurations géométriques"),
        ("dataset_examples.png", "Exemples MPII et points MediaPipe"),
    ):
        p = ROOT / "outputs" / "posture" / filename
        if p.exists():
            st.markdown(f"#### {title}")
            st.image(str(p), use_container_width=True)
    with st.expander("Voir les prédictions de test"):
        st.dataframe(test_predictions, hide_index=True, use_container_width=True)

with tab_temporal:
    st.markdown("### Lissage temporel et webcam")
    st.markdown(
        "Le filtre **One Euro** lisse chaque coordonnée (99 dimensions) avec une fréquence de coupure adaptative : "
        "stable quand la personne bouge peu, réactif quand elle bouge vite. Un vote majoritaire glissant stabilise ensuite la classe."
    )
    tc = st.columns(3)
    with tc[0]:
        card(f"−{temporal['jitter']['reduction_pct']:.0f} %", "sautillage des points", "One Euro vs brut — séquence MPII perturbée", TEAL)
    with tc[1]:
        card(f"{temporal['stability']['raw_switches']} → {temporal['stability']['smooth_switches']}", "changements de classe", "sur 60 trames, avant / après lissage", CORAL)
    with tc[2]:
        card(f"{temporal['jitter']['raw_mean'] * 100:.2f} → {temporal['jitter']['filtered_mean'] * 100:.2f}", "saut moyen (×100)", "translation, rotation, bruit contrôlés", GOLD)
    p = ROOT / "outputs" / "posture" / "temporal_filter.png"
    if p.exists():
        st.image(str(p), caption="Séquence MPII debout de 60 trames ; perturbations synthétiques (±2,5 px, ±1,4°, bruit σ=2,4).", use_container_width=True)
    st.markdown("#### Reconnaissance en temps réel")
    st.markdown(
        "Pour le flux continu, lancer dans un terminal avec une webcam :\n"
        "```powershell\npython scripts/webcam_demo.py\n```\n"
        "Options : `--model knn`, `--no-smooth`, `--output outputs/videos/webcam_annote.mp4`. "
        "Le script OpenCV affiche le squelette MediaPipe, la posture lissée et les FPS ; `q` quitte."
    )
    st.markdown(
        '<div class="callout"><b>Webcam non disponible ?</b> Le script accepte aussi une vidéo : '
        '<code>python scripts/webcam_demo.py --source outputs/videos/demo_posture.mp4</code>. '
        'La vidéo ci-dessous a été générée à partir de trois images MPII (debout, assis, bras levés) pour tester toute la chaîne.</div>',
        unsafe_allow_html=True,
    )
    video_path = ROOT / "outputs" / "videos" / "demo_posture.mp4"
    if video_path.exists():
        st.video(str(video_path))
    demo_path = ROOT / "outputs" / "posture" / "demo_video.json"
    if demo_path.exists():
        demo = load_json("outputs/posture/demo_video.json")
        st.caption(
            f"Débit mesuré sur la vidéo : {demo.get('smooth', {}).get('fps_moyen', 0):.1f} images/s avec lissage. "
            "La vidéo est un support de test synthétique, pas une évaluation de reconnaissance en direct."
        )

with tab_method:
    st.markdown("### Quatre phases, une chaîne")
    steps = [
        ("01", "Prétraitement", "Normalisation de la résolution, lecture vidéo, filtre One Euro par coordonnée et vote majoritaire."),
        ("02", "Extraction", "MediaPipe Pose (BlazePose) sur CPU : 33 points 3D par trame, coordonnées image et monde."),
        ("03", "Apprentissage", "Features centrées sur le bassin, normalisées par la longueur du tronc ; KNN et SVM RBF comparés en validation croisée groupée."),
        ("04", "Reconnaissance", "Webcam ou vidéo : inférence MediaPipe, features, modèle sauvegardé, posture affichée en temps réel."),
    ]
    cols = st.columns(4, gap="medium")
    for col, (num, title, body) in zip(cols, steps):
        with col:
            st.markdown(f'<div class="stepbox"><div class="num">{num}</div><div class="ttl">{title}</div><div class="txt">{body}</div></div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="tealbox"><b>Place d’OpenPose.</b> Le moteur OpenPose BODY_25 du projet initial reste disponible '
        'dans <code>app/streamlit_app.py</code> et le rapport v1 pour la comparaison des approches. La chaîne principale '
        'du sujet 9 suit la consigne : MediaPipe Pose pour les features et KNN/SVM pour la posture.</div>', unsafe_allow_html=True)
    teaser = ROOT / "outputs" / "figures" / "teaser.png"
    if teaser.exists():
        st.image(str(teaser), caption="Référence OpenPose BODY_25 — projet initial conservé comme baseline.", use_container_width=True)
    st.markdown(
        "**Limites.** Après détection : 335 images d'entraînement (113 debout, 110 assis, 112 bras levés) et 78 images de test "
        "(28 debout, 22 assis, 28 bras levés) ; classes issues d'activités MPII et d'une règle géométrique pour « bras levés » ; "
        "confusion principale assis/debout ; évaluation sur images fixes et non sur vidéos réelles. "
        "Les prédictions sont une aide à la lecture, jamais un diagnostic."
    )

st.markdown("---")
st.caption("PoseVision · Sujet 9 · MediaPipe Pose 33 points · KNN / SVM · MPII Human Pose · EMSI — IA & Big Data · 2026–2027")
