"""Génère le notebook de démonstration PoseVision."""

from pathlib import Path

import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    nb = nbf.v4.new_notebook()
    cells = []
    cells.append(nbf.v4.new_markdown_cell(
        "# PoseVision — démonstration reproductible\n\n"
        "**Projet de Vision artificielle — OpenPose BODY_25 — IA & Big Data**\n\n"
        "Ce notebook montre comment charger le moteur, inférer une pose, lire les indicateurs "
        "de posture et vérifier une prédiction contre la vérité terrain COCO. Il suppose que "
        "les dépendances sont installées et que le modèle est présent dans `models/`. "
        "Exécutez les cellules depuis la racine du projet."
    ))
    cells.append(nbf.v4.new_code_cell(
        "import sys, json\n"
        "from pathlib import Path\n"
        "import cv2\n"
        "import numpy as np\n"
        "import matplotlib.pyplot as plt\n\n"
        "ROOT = Path.cwd()\n"
        "if str(ROOT) not in sys.path:\n"
        "    sys.path.insert(0, str(ROOT))\n\n"
        "from src.engine import OpenPoseBODY25\n"
        "from src.drawing import draw_pose\n"
        "from src.angles import compute_posture"
    ))
    cells.append(nbf.v4.new_markdown_cell(
        "## 1. Charger le modèle BODY_25\n\n"
        "Le moteur lit le prototxt et les poids Caffe avec OpenCV DNN. Le modèle est pré-entraîné : "
        "aucune étape d'apprentissage n'est nécessaire."
    ))
    cells.append(nbf.v4.new_code_cell(
        "engine = OpenPoseBODY25(net_height=368)\n"
        "print('Modèle chargé :', engine.prototxt.name, '| hauteur réseau :', engine.net_height)"
    ))
    cells.append(nbf.v4.new_markdown_cell(
        "## 2. Inférer et afficher le squelette\n\n"
        "L'image de référence contient une personne. Le résultat contient 25 points (x, y, confiance) "
        "et la liste des membres acceptés."
    ))
    cells.append(nbf.v4.new_code_cell(
        "image = cv2.imread('data/samples/opencv_pose.png')\n"
        "result = engine.infer(image, keep_maps=True)\n"
        "best = result.best_person()\n"
        "print('Personnes :', len(result.persons), '| points :', best.joint_count, "
        "'| confiance moyenne :', round(best.score, 3))\n"
        "print('Latence réseau (ms) :', round(result.elapsed_ms, 1))\n\n"
        "annotated = draw_pose(image, result)\n"
        "plt.figure(figsize=(7, 8))\n"
        "plt.imshow(cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB))\n"
        "plt.axis('off')\n"
        "plt.title('Pose estimée par OpenPose BODY_25')\n"
        "plt.show()"
    ))
    cells.append(nbf.v4.new_markdown_cell(
        "## 3. Indicateurs géométriques\n\n"
        "Les angles sont donnés en degrés. La qualité dépend de la confiance minimale des trois points "
        "qui définissent chaque angle ; elle n'est pas un diagnostic."
    ))
    cells.append(nbf.v4.new_code_cell(
        "posture = compute_posture(best)\n"
        "for item in posture['angles']:\n"
        "    print(f\"{item['label']:16s} : {str(item['value_deg']):>6s}° | {item['quality']}\")\n"
        "print('\\nInclinaison du tronc :', posture['trunk_tilt'])\n"
        "print('Inclinaison des épaules :', posture['shoulder_tilt'])\n"
        "print('Décalage épaules / hanches :', posture['shoulder_hip_offset'])"
    ))
    cells.append(nbf.v4.new_markdown_cell(
        "## 4. Vérifier une prédiction contre COCO\n\n"
        "On utilise la première image du manifeste d'évaluation. La prédiction retenue est celle qui "
        "maximise l'OKS avec l'unique personne annotée."
    ))
    cells.append(nbf.v4.new_code_cell(
        "from src.evaluation import oks, prediction_to_coco17, evaluate_prediction\n\n"
        "manifest = json.loads(Path('data/eval/manifest.json').read_text(encoding='utf-8'))\n"
        "entry = manifest['images'][0]\n"
        "image = cv2.imread(entry['path'])\n"
        "result = engine.infer(image)\n"
        "gt = np.asarray(entry['gt']['keypoints_coco17'], dtype=float)\n"
        "bbox = entry['gt']['bbox_xywh']\n\n"
        "best_index, best_person = max(\n"
        "    enumerate(result.persons),\n"
        "    key=lambda item: oks(prediction_to_coco17(item[1]), gt, bbox),\n"
        ")\n"
        "metrics = evaluate_prediction(best_person, gt, bbox)\n"
        "print('Image :', entry['file_name'], '| strate :', entry['stratum'])\n"
        "for key in ['oks', 'pck_05', 'pck_10', 'pck_20', 'joints_gt', 'joints_predicted']:\n"
        "    print(f'{key:16s} : {metrics[key]}')"
    ))
    cells.append(nbf.v4.new_markdown_cell(
        "## 5. Interprétation\n\n"
        "- Un PCK de 1 signifie que tous les points annotés sont sous la tolérance ; un point manquant "
        "compte comme un échec.\n"
        "- L'OKS varie de 0 à 1 et pondère les points par la surface de la personne et l'incertitude "
        "d'annotation.\n"
        "- Les intervalles de confiance du rapport sont obtenus par bootstrap au niveau image "
        "(5 000 tirages).\n\n"
        "Pour l'évaluation complète : `python scripts/run_experiments.py`."
    ))
    nb.cells = cells
    nb.metadata["kernelspec"] = {"display_name": "Python 3", "language": "python", "name": "python3"}
    nb.metadata["language_info"] = {"name": "python"}
    output = ROOT / "notebooks" / "01_demo_openpose.ipynb"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(nbf.writes(nb), encoding="utf-8")
    print(f"Notebook écrit : {output}")


if __name__ == "__main__":
    main()
