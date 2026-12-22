"""Interface de démonstration PoseVision — Streamlit.

Lancement depuis la racine du projet :
    streamlit run app/streamlit_app.py
"""

from __future__ import annotations

import io
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.angles import compute_posture  # noqa: E402
from src.body25 import PART_GROUPS, PART_NAMES  # noqa: E402
from src.drawing import draw_pose  # noqa: E402
from src.engine import OpenPoseBODY25  # noqa: E402

st.set_page_config(
    page_title="PoseVision — OpenPose BODY_25",
    page_icon="◉",
    layout="wide",
    initial_sidebar_state="expanded",
)

ACCENT = "#E76F51"
INK = "#132238"
PAPER = "#FAF7F0"
TEAL = "#147D8C"

st.markdown(
    f"""
    <style>
    :root {{ --ink: {INK}; --accent: {ACCENT}; --paper: {PAPER}; --teal: {TEAL}; }}
    .stApp {{ background: linear-gradient(180deg, #FAF7F0 0%, #F3EFE5 100%); color: var(--ink); }}
    [data-testid="stSidebar"] {{ background: #132238; color: #F7F3E9; }}
    [data-testid="stSidebar"] * {{ color: #F7F3E9; }}
    [data-testid="stSidebar"] .stSlider label, [data-testid="stSidebar"] .stSelectbox label {{ color: #F7F3E9 !important; }}
    [data-testid="stSidebar"] .stRadio label {{ color: #F7F3E9 !important; }}
    .block-container {{ max-width: 1420px; padding-top: 2.0rem; padding-bottom: 3rem; }}
    h1, h2, h3 {{ font-family: Georgia, 'Times New Roman', serif; color: var(--ink); letter-spacing: -0.02em; }}
    .hero {{
        background: linear-gradient(125deg, #132238 0%, #1C3652 62%, #22556A 100%);
        border-radius: 22px; padding: 2.2rem 2.5rem 2.0rem 2.5rem; color: #F7F3E9;
        box-shadow: 0 18px 44px rgba(19, 34, 56, 0.22); margin-bottom: 1.35rem;
        position: relative; overflow: hidden;
    }}
    .hero:after {{
        content: ""; position: absolute; width: 280px; height: 280px; right: -70px; top: -115px;
        border-radius: 50%; border: 42px solid rgba(231,111,81,.22);
    }}
    .hero .eyebrow {{ color: #F4C7A8; text-transform: uppercase; letter-spacing: .16em; font-size: .74rem; font-weight: 700; }}
    .hero h1 {{ color: #FFF9EF; font-size: 2.75rem; margin: .35rem 0 .45rem 0; line-height: 1.04; }}
    .hero p {{ color: #DCE5E7; font-size: 1.02rem; max-width: 840px; margin: 0; }}
    .pill {{
        display: inline-block; background: rgba(255,255,255,.10); border: 1px solid rgba(255,255,255,.22);
        padding: .22rem .68rem; border-radius: 999px; font-size: .76rem; margin: .65rem .35rem 0 0;
    }}
    .panel {{
        background: rgba(255,255,255,.68); border: 1px solid #E6DDCD; border-radius: 16px;
        padding: 1.1rem 1.2rem; margin: .45rem 0 .9rem 0;
        box-shadow: 0 4px 18px rgba(19,34,56,.045);
    }}
    .metric-card {{
        background: #FFFCF6; border: 1px solid #E3D9C8; border-top: 4px solid var(--accent);
        border-radius: 14px; padding: .9rem 1rem .8rem 1rem; min-height: 105px;
    }}
    .metric-card .value {{ font-family: Georgia, serif; font-size: 1.85rem; color: var(--ink); line-height: 1; }}
    .metric-card .label {{ text-transform: uppercase; font-size: .67rem; letter-spacing: .12em; color: #6B756F; margin-top: .45rem; font-weight: 700; }}
    .metric-card .sub {{ font-size: .78rem; color: #8B725A; margin-top: .22rem; }}
    .callout {{ background: #FFF2E8; border-left: 4px solid var(--accent); padding: .85rem 1rem; border-radius: 0 12px 12px 0; font-size: .88rem; }}
    .algo-box {{ background: #132238; color: #EDF3F3; border-radius: 16px; padding: 1.15rem 1.3rem; }}
    .algo-box b {{ color: #FFD08A; }}
    .legend-dot {{ display:inline-block; width:.66rem; height:.66rem; border-radius:50%; margin-right:.35rem; }}
    .stTabs [data-baseweb="tab-list"] {{ gap: .35rem; }}
    .stTabs [data-baseweb="tab"] {{ background: rgba(255,255,255,.5); border-radius: 10px 10px 0 0; padding: .55rem 1.0rem; }}
    .stTabs [aria-selected="true"] {{ background: #132238 !important; color: #FFF6E8 !important; }}
    .stDownloadButton button {{ background: #132238; color: #FFF6E8; border: 0; border-radius: 10px; }}
    footer {{ visibility: hidden; }}
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource(show_spinner=False)
def load_engine() -> OpenPoseBODY25:
    return OpenPoseBODY25(net_height=368)


def metric_card(value: str, label: str, sub: str = "") -> None:
    st.markdown(
        f'<div class="metric-card"><div class="value">{value}</div>'
        f'<div class="label">{label}</div><div class="sub">{sub}</div></div>',
        unsafe_allow_html=True,
    )


def decode_upload(uploaded) -> np.ndarray | None:
    try:
        data = np.frombuffer(uploaded.getvalue(), dtype=np.uint8)
        return cv2.imdecode(data, cv2.IMREAD_COLOR)
    except Exception:
        return None


def quality_badge(level: str) -> str:
    return {"fiable": "●●● fiable", "modérée": "●●○ modérée", "faible": "●○○ faible"}.get(level, level)


@st.cache_data(show_spinner=False)
def load_json(relative_path: str):
    return json.loads((ROOT / relative_path).read_text(encoding="utf-8"))


st.markdown(
    """
    <div class="hero">
      <div class="eyebrow">Vision artificielle · IA &amp; Big Data · Projet ingénieur</div>
      <h1>PoseVision</h1>
      <p><b>Estimation de pose humaine 2D avec OpenPose BODY_25.</b> Détection des points clés,
      décodage des Part Affinity Fields, lecture géométrique de la posture et banc d'évaluation reproductible.</p>
      <span class="pill">25 points clés</span><span class="pill">26 membres</span>
      <span class="pill">Bottom-up</span><span class="pill">CPU / GPU</span><span class="pill">Explicable</span>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.markdown("## ◉ PoseVision")
    st.caption("OpenPose BODY_25 · Vision artificielle")
    st.markdown("---")
    st.markdown("### Paramètres d'inférence")
    net_height = st.select_slider(
        "Résolution réseau (hauteur, px)",
        options=[256, 320, 368, 416, 480, 512],
        value=368,
        help="Le côté court est redimensionné ; le ratio de l'image est conservé. 368 px est le réglage de référence.",
    )
    heatmap_threshold = st.slider("Seuil des cartes de chaleur", 0.05, 0.50, 0.10, 0.05)
    paf_threshold = st.slider("Seuil d'association PAF", 0.00, 0.30, 0.05, 0.01)
    max_people = st.slider("Nombre maximal de personnes", 1, 16, 8, 1)
    st.markdown("---")
    st.markdown("### Modèle")
    st.success("BODY_25 Caffe — pré-entraîné")
    st.caption(
        "Sortie : 25 cartes de chaleur + 52 canaux PAF. "
        "Décodage : intégration linéaire, appariement biparti glouton."
    )
    st.markdown("---")
    st.caption(
        "Usage académique. Les prédictions sont des estimations et non des mesures cliniques. "
        "Ne pas téléverser de données personnelles sensibles."
    )

engine: OpenPoseBODY25 | None = None
try:
    engine = load_engine()
except Exception as exc:
    st.warning(
        "Le modèle OpenPose BODY_25 n'a pas pu être chargé. "
        "Exécutez `python scripts/download_models.py`, puis rechargez l'application. "
        f"Détail : {exc}"
    )

tab_live, tab_gallery, tab_results, tab_learn = st.tabs(
    ["Analyser une image", "Galerie multi-personnes", "Résultats & méthode", "Comprendre OpenPose"]
)

with tab_live:
    left, right = st.columns([1.12, 0.88], gap="large")
    with left:
        st.markdown("### Image à analyser")
        source = st.radio(
            "Source de l'image",
            ["Image de démonstration", "Téléverser une image"],
            horizontal=True,
            label_visibility="collapsed",
        )
        image = None
        source_name = "demo"
        if source == "Image de démonstration":
            sample_paths = [ROOT / "data/samples/opencv_pose.png"]
            for name in ("000000512929.jpg", "000000402720.jpg", "000000548339.jpg"):
                candidate = ROOT / "data/samples/gallery" / name
                if candidate.exists():
                    sample_paths.append(candidate)
            labels = ["Sujet seul — référence OpenCV", "Deux personnes — cuisine", "Trois personnes — restaurant", "Sport — baseball multi-personnes"]
            choice = st.selectbox("Choisir une image", range(len(sample_paths)), format_func=lambda i: labels[i])
            image = cv2.imread(str(sample_paths[choice]))
            source_name = sample_paths[choice].stem
        else:
            uploaded = st.file_uploader(
                "Format accepté : JPG, PNG, WEBP", type=["jpg", "jpeg", "png", "webp"]
            )
            if uploaded is not None:
                image = decode_upload(uploaded)
                source_name = Path(uploaded.name).stem
        if image is not None:
            st.image(cv2.cvtColor(image, cv2.COLOR_BGR2RGB), caption="Image source", width="stretch")
        else:
            st.info("Téléversez une image pour lancer l'analyse.")

    with right:
        st.markdown("### Lecture de la pose")
        if image is not None and engine is not None:
            with st.spinner("Inférence OpenPose et décodage des PAF…"):
                try:
                    result = engine.infer(
                        image,
                        net_height=net_height,
                        heatmap_threshold=heatmap_threshold,
                        paf_threshold=paf_threshold,
                        max_people=max_people,
                    )
                    overlay = draw_pose(image, result)
                except Exception as exc:
                    st.error(f"Échec de l'inférence : {exc}")
                    result = None
                    overlay = None
            if result is not None and overlay is not None:
                st.image(
                    cv2.cvtColor(overlay, cv2.COLOR_BGR2RGB),
                    caption="Squelette estimé — les couleurs distinguent gauche, droite, axe central et visage.",
                    width="stretch",
                )
                c1, c2, c3 = st.columns(3)
                with c1:
                    metric_card(str(len(result.persons)), "Personnes", "composantes de squelette")
                with c2:
                    metric_card(f"{result.elapsed_ms:.0f} ms", "Inférence réseau", "forward seul, CPU")
                with c3:
                    best_now = result.best_person()
                    metric_card(
                        f"{best_now.joint_count if best_now else 0}/25",
                        "Points principaux",
                        f"confiance {best_now.score:.2f}" if best_now else "aucune pose",
                    )
                if not result.persons:
                    st.warning(
                        "Aucun squelette stable détecté. Essayez une résolution plus élevée "
                        "ou abaissez légèrement les seuils."
                    )
                else:
                    options = list(range(len(result.persons)))
                    chosen = st.selectbox(
                        "Personne analysée",
                        options,
                        format_func=lambda i: (
                            f"Personne {i + 1} — {result.persons[i].joint_count} points, "
                            f"confiance moyenne {result.persons[i].score:.2f}"
                        ),
                    )
                    person = result.persons[chosen]
                    posture = compute_posture(person)
                    st.markdown("#### Indicateurs géométriques")
                    cols = st.columns(3)
                    trunk = posture.get("trunk_tilt")
                    shoulder = posture.get("shoulder_tilt")
                    offset = posture.get("shoulder_hip_offset")
                    with cols[0]:
                        metric_card(
                            f"{trunk['value_deg']:.1f}°" if trunk else "—",
                            "Inclinaison du tronc",
                            f"{trunk['status']} · {trunk['quality']}" if trunk else "point manquant",
                        )
                    with cols[1]:
                        metric_card(
                            f"{shoulder['value_deg']:.1f}°" if shoulder else "—",
                            "Inclinaison des épaules",
                            f"{shoulder['status']} · {shoulder['quality']}" if shoulder else "point manquant",
                        )
                    with cols[2]:
                        metric_card(
                            f"{offset['value_pct']:.0f} %" if offset else "—",
                            "Décalage épaules / hanches",
                            f"{offset['status']} · {offset['quality']}" if offset else "point manquant",
                        )
                    angle_rows = []
                    for item in posture["angles"]:
                        angle_rows.append(
                            {
                                "Articulation": item["label"],
                                "Angle (°)": item["value_deg"] if item["value_deg"] is not None else "—",
                                "Confiance": item["confidence"],
                                "Qualité": quality_badge(item["quality"]),
                            }
                        )
                    st.dataframe(pd.DataFrame(angle_rows), hide_index=True, width="stretch")
                    st.markdown(
                        '<div class="callout">Ces seuils sont des heuristiques de démonstration '
                        '(tronc : 10°/20° ; épaules : 5°/12°). Ils ne constituent pas un diagnostic '
                        'et ne sont pas validés cliniquement. La qualité dépend fortement de '
                        'l’occlusion et de la résolution.</div>',
                        unsafe_allow_html=True,
                    )
                    with st.expander("Table des 25 points clés"):
                        rows = [
                            {
                                "ID": idx,
                                "Point": PART_NAMES[idx],
                                "x (px)": round(float(person.keypoints[idx, 0]), 1),
                                "y (px)": round(float(person.keypoints[idx, 1]), 1),
                                "Confiance": round(float(person.keypoints[idx, 2]), 3),
                                "Visible": "oui" if person.keypoints[idx, 2] >= 0.1 else "non",
                            }
                            for idx in range(25)
                        ]
                        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
                    payload = {
                        "source": source_name,
                        "settings": {
                            "net_height": net_height,
                            "heatmap_threshold": heatmap_threshold,
                            "paf_threshold": paf_threshold,
                        },
                        "result": result.to_dict(),
                        "posture": posture,
                    }
                    st.download_button(
                        "Télécharger le résultat JSON",
                        data=json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8"),
                        file_name=f"posevision_{source_name}.json",
                        mime="application/json",
                    )
                ok, encoded = cv2.imencode(".jpg", overlay, [cv2.IMWRITE_JPEG_QUALITY, 94])
                if ok:
                    st.download_button(
                        "Télécharger l'image annotée",
                        data=encoded.tobytes(),
                        file_name=f"posevision_{source_name}_annote.jpg",
                        mime="image/jpeg",
                    )
        else:
            st.markdown(
                """
                <div class="panel">
                <b>Ce que montre l'analyse</b><br><br>
                1. Le réseau produit 25 cartes de probabilité et 26 champs vectoriels.<br>
                2. Les maxima des cartes donnent les points candidats.<br>
                3. L'intégration des PAF relie les points compatibles en membres.<br>
                4. Les composantes connexes forment les personnes.<br>
                5. Les angles et inclinaisons sont calculés sur les points retenus.
                </div>
                """,
                unsafe_allow_html=True,
            )

with tab_gallery:
    st.markdown("### Galerie multi-personnes")
    st.caption(
        "Images COCO val2017 contenant plusieurs personnes annotées. "
        "Elles illustrent le régime bottom-up : une seule passe réseau, puis un décodage multi-personnes."
    )
    gallery_info = [
        ("000000512929.jpg", "Deux personnes — interaction proche et bras qui se croisent."),
        ("000000402720.jpg", "Trois personnes — scène de repas, faible contraste et avant-plans."),
        ("000000548339.jpg", "Baseball — mouvement rapide, spectateurs et occultations partielles."),
    ]
    gallery_rows = st.columns(3, gap="medium")
    for col, (filename, caption) in zip(gallery_rows, gallery_info):
        precomputed = ROOT / "outputs/examples/gallery" / f"{Path(filename).stem}_pose.jpg"
        original = ROOT / "data/samples/gallery" / filename
        with col:
            if precomputed.exists():
                st.image(str(precomputed), width="stretch")
            elif original.exists():
                st.image(str(original), width="stretch")
            st.caption(caption)
    st.markdown(
        '<div class="callout">Le décodage bottom-up ne sépare pas parfaitement les personnes : '
        'des fragments peuvent apparaître chez les spectateurs ou lorsque deux squelettes se chevauchent. '
        'Les scores de confiance servent de garde-fou, pas de vérité.</div>',
        unsafe_allow_html=True,
    )
    st.markdown("#### Ce que le modèle voit")
    for title, relative in [
        ("Architecture deux branches", "outputs/figures/architecture_openpose.png"),
        ("Cartes de chaleur et PAF", "outputs/figures/heatmaps_paf.png"),
        ("Squelette BODY_25", "outputs/figures/squelette_body25.png"),
    ]:
        if (ROOT / relative).exists():
            with st.expander(title):
                st.image(str(ROOT / relative), width="stretch")

with tab_results:
    st.markdown("### Résultats expérimentaux")
    metrics_path = ROOT / "outputs/metrics/metrics.json"
    if not metrics_path.exists():
        st.info("Les résultats ne sont pas encore générés. Exécutez `python scripts/run_experiments.py`.")
    else:
        metrics_data = load_json("outputs/metrics/metrics.json")
        agg = metrics_data.get("agregat", metrics_data)
        cols = st.columns(4)
        with cols[0]:
            metric_card(f"{agg['pck_10'] * 100:.1f} %", "PCK @ 0,1", f"IC 95 % : {agg['ic95_pck_10'][0] * 100:.1f}–{agg['ic95_pck_10'][1] * 100:.1f} %")
        with cols[1]:
            metric_card(f"{agg['oks_moyen']:.3f}", "OKS moyen", f"IC 95 % : {agg['ic95_oks'][0]:.3f}–{agg['ic95_oks'][1]:.3f}")
        with cols[2]:
            metric_card(f"{agg['n_images']}", "Images évaluées", "COCO val2017 · 3 strates")
        with cols[3]:
            metric_card(f"{agg['taux_presence'] * 100:.1f} %", "Points prédits", f"{agg['joints_gt']} points annotés")
        st.caption(
            "Protocole : 24 images à personne unique annotée, appariement par OKS, "
            "confiance minimale de 0,1. Les intervalles sont des bootstrap percentile au niveau image (5 000 tirages)."
        )
        for figure, caption in [
            ("pck_par_point.png", "PCK@0,1 par point clé — les extrémités et le visage sont les plus fragiles."),
            ("pck_courbe.png", "Sensibilité du PCK au seuil de tolérance."),
            ("resolution_tradeoff.png", "Compromis résolution / précision / latence."),
            ("qualitatif_4.png", "Résultats qualitatifs sur quatre images."),
        ]:
            path = ROOT / "outputs/figures" / figure
            if path.exists():
                st.markdown(f"#### {caption}")
                st.image(str(path), width="stretch")
        with st.expander("Voir les données détaillées"):
            st.markdown("**Métriques par point clé**")
            st.dataframe(pd.DataFrame(agg["par_point"]), hide_index=True, width="stretch")
            st.markdown("**Métriques par image**")
            st.dataframe(pd.read_csv(ROOT / "outputs/metrics/metrics_per_image.csv"), hide_index=True, width="stretch")

with tab_learn:
    st.markdown("### Comprendre OpenPose en quatre idées")
    c1, c2 = st.columns(2, gap="large")
    with c1:
        st.markdown(
            """
            <div class="panel">
            <b>1 · Bottom-up, pas boîte puis squelette</b><br><br>
            OpenPose prédit simultanément les points de toutes les personnes. Il n'a pas besoin
            d'un détecteur de personnes en amont : le nombre de personnes émerge du décodage.
            </div>
            <div class="panel">
            <b>2 · Cartes de chaleur</b><br><br>
            Pour chacun des 25 points BODY_25, le réseau produit une carte de confiance.
            Un maximum local indique un point candidat. Les points ne sont pas des pixels
            indépendants : le réseau partage des features convolutives entre eux.
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            """
            <div class="panel">
            <b>3 · Part Affinity Fields</b><br><br>
            Pour chaque membre, deux canaux encodent un champ vectoriel : direction et
            orientation le long du segment. En intégrant ce champ entre deux candidats,
            on mesure leur compatibilité anatomique.
            </div>
            <div class="panel">
            <b>4 · Appariement biparti glouton</b><br><br>
            Pour chaque membre, les meilleures associations sont retenues sans réutiliser
            un candidat. Les membres partagent ensuite leurs points pour former des
            composantes connexes, donc des personnes.
            </div>
            """,
            unsafe_allow_html=True,
        )
    st.markdown("#### Les cinq familles de points")
    legend = [
        ("Centre / axe", "Cou, bassin", "#FFD166"),
        ("Côté droit du sujet", "Épaule, coude, poignet, hanche, genou, cheville", "#FF6B5E"),
        ("Côté gauche du sujet", "Épaule, coude, poignet, hanche, genou, cheville", "#35D0BA"),
        ("Visage", "Nez, yeux, oreilles", "#C8A2FF"),
        ("Pieds", "Orteils et talons", "#9BE564"),
    ]
    for label, desc, color in legend:
        st.markdown(
            f'<span class="legend-dot" style="background:{color}"></span> '
            f'<b>{label}</b> — {desc}',
            unsafe_allow_html=True,
        )
    st.markdown("---")
    st.caption(
        "PoseVision · Projet de Vision artificielle · Filière IA & Big Data · "
        "Modèle OpenPose BODY_25 (CMU Perceptual Computing Lab), inférence OpenCV DNN."
    )
