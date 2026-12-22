"""Définitions du modèle OpenPose BODY_25 et correspondance avec COCO-17.

Les indices, les noms et l'ordre des paires de membres suivent le dépôt
officiel OpenPose (CMU Perceptual Computing Lab). Le réseau utilisé ici est le
modèle Caffe BODY_25 pré-entraîné, exécuté avec le module DNN d'OpenCV.
"""

from __future__ import annotations

from typing import Final

PART_NAMES: Final[tuple[str, ...]] = (
    "Nez",
    "Cou",
    "Épaule droite",
    "Coude droit",
    "Poignet droit",
    "Épaule gauche",
    "Coude gauche",
    "Poignet gauche",
    "Bassin",
    "Hanche droite",
    "Genou droit",
    "Cheville droite",
    "Hanche gauche",
    "Genou gauche",
    "Cheville gauche",
    "Œil droit",
    "Œil gauche",
    "Oreille droite",
    "Oreille gauche",
    "Gros orteil gauche",
    "Petit orteil gauche",
    "Talon gauche",
    "Gros orteil droit",
    "Petit orteil droit",
    "Talon droit",
)

PART_NAMES_EN: Final[tuple[str, ...]] = (
    "Nose",
    "Neck",
    "RShoulder",
    "RElbow",
    "RWrist",
    "LShoulder",
    "LElbow",
    "LWrist",
    "MidHip",
    "RHip",
    "RKnee",
    "RAnkle",
    "LHip",
    "LKnee",
    "LAnkle",
    "REye",
    "LEye",
    "REar",
    "LEar",
    "LBigToe",
    "LSmallToe",
    "LHeel",
    "RBigToe",
    "RSmallToe",
    "RHeel",
)

# Ordre EXACT des 26 canaux de Part Affinity Fields (52 canaux) du modèle
# BODY_25. Il diffère légèrement de l'ordre de dessin : les deux paires
# épaule-oreille sont présentes dans les PAF mais pas dans le rendu officiel.
PAF_PAIRS: Final[tuple[tuple[int, int], ...]] = (
    (1, 8),
    (1, 2),
    (1, 5),
    (2, 3),
    (3, 4),
    (5, 6),
    (6, 7),
    (8, 9),
    (9, 10),
    (10, 11),
    (8, 12),
    (12, 13),
    (13, 14),
    (1, 0),
    (0, 15),
    (15, 17),
    (0, 16),
    (16, 18),
    (2, 17),
    (5, 18),
    (14, 19),
    (19, 20),
    (14, 21),
    (11, 22),
    (22, 23),
    (11, 24),
)

# Ordre des 26 paires dans les canaux du modèle Caffe BODY_25 (et non dans
# l'ordre de la liste précédente). Cette permutation a été vérifiée
# empiriquement sur les réponses du réseau : chaque paire de canaux score au
# mieux le membre attendu. Elle est indispensable pour un décodage correct.
MODEL_PAF_ORDER: Final[tuple[int, ...]] = (
    0,   # cou -> bassin
    8,   # hanche droite -> genou droit
    9,   # genou droit -> cheville droite
    7,   # bassin -> hanche droite
    10,  # bassin -> hanche gauche
    11,  # hanche gauche -> genou gauche
    12,  # genou gauche -> cheville gauche
    1,   # cou -> épaule droite
    3,   # épaule droite -> coude droit
    4,   # coude droit -> poignet droit
    18,  # épaule droite -> oreille droite
    2,   # cou -> épaule gauche
    5,   # épaule gauche -> coude gauche
    6,   # coude gauche -> poignet gauche
    19,  # épaule gauche -> oreille gauche
    13,  # cou -> nez
    14,  # nez -> œil droit
    16,  # nez -> œil gauche
    15,  # œil droit -> oreille droite
    17,  # œil gauche -> oreille gauche
    20,  # cheville gauche -> gros orteil gauche
    21,  # gros orteil gauche -> petit orteil gauche
    22,  # cheville gauche -> talon gauche
    23,  # cheville droite -> gros orteil droit
    24,  # gros orteil droit -> petit orteil droit
    25,  # cheville droite -> talon droit
)

# Paires utilisées pour le rendu du squelette (ordre du dépôt OpenPose).
RENDER_PAIRS: Final[tuple[tuple[int, int], ...]] = (
    (1, 8),
    (1, 2),
    (1, 5),
    (2, 3),
    (3, 4),
    (5, 6),
    (6, 7),
    (8, 9),
    (9, 10),
    (10, 11),
    (8, 12),
    (12, 13),
    (13, 14),
    (1, 0),
    (0, 15),
    (15, 17),
    (0, 16),
    (16, 18),
    (14, 19),
    (19, 20),
    (14, 21),
    (11, 22),
    (22, 23),
    (11, 24),
)

# Familles de points pour la colorisation du squelette.
PART_GROUPS: Final[tuple[str, ...]] = (
    "face",       # 0 nez
    "center",     # 1 cou
    "right",      # 2 épaule droite
    "right",      # 3 coude droit
    "right",      # 4 poignet droit
    "left",       # 5 épaule gauche
    "left",       # 6 coude gauche
    "left",       # 7 poignet gauche
    "center",     # 8 bassin
    "right",      # 9 hanche droite
    "right",      # 10 genou droit
    "right",      # 11 cheville droite
    "left",       # 12 hanche gauche
    "left",       # 13 genou gauche
    "left",       # 14 cheville gauche
    "face",       # 15 œil droit
    "face",       # 16 œil gauche
    "face",       # 17 oreille droite
    "face",       # 18 oreille gauche
    "feet_left",  # 19 gros orteil gauche
    "feet_left",  # 20 petit orteil gauche
    "feet_left",  # 21 talon gauche
    "feet_right", # 22 gros orteil droit
    "feet_right", # 23 petit orteil droit
    "feet_right", # 24 talon droit
)

# Palette BGR (OpenCV), lisible sur fonds clairs comme foncés.
GROUP_COLORS_BGR: Final[dict[str, tuple[int, int, int]]] = {
    "center": (102, 209, 255),      # or
    "left": (190, 208, 53),         # turquoise
    "right": (104, 107, 255),       # corail
    "face": (242, 178, 198),        # lilas
    "feet_left": (110, 226, 158),
    "feet_right": (92, 166, 255),
}

PART_COLORS_BGR: Final[tuple[tuple[int, int, int], ...]] = tuple(
    GROUP_COLORS_BGR[group] for group in PART_GROUPS
)

PAIR_COLORS_BGR: Final[tuple[tuple[int, int, int], ...]] = tuple(
    GROUP_COLORS_BGR[PART_GROUPS[b]] for a, b in RENDER_PAIRS
)

# Correspondance BODY_25 -> COCO-17 (indices des points COCO).
BODY25_TO_COCO17: Final[dict[int, int]] = {
    0: 0,    # nez
    5: 5,    # épaule gauche
    2: 6,    # épaule droite
    6: 7,    # coude gauche
    3: 8,    # coude droit
    7: 9,    # poignet gauche
    4: 10,   # poignet droit
    12: 11,  # hanche gauche
    9: 12,   # hanche droite
    13: 13,  # genou gauche
    10: 14,  # genou droit
    14: 15,  # cheville gauche
    11: 16,  # cheville droite
    16: 1,   # œil gauche
    15: 2,   # œil droit
    18: 3,   # oreille gauche
    17: 4,   # oreille droite
}

COCO17_NAMES: Final[tuple[str, ...]] = (
    "Nez",
    "Œil gauche",
    "Œil droit",
    "Oreille gauche",
    "Oreille droite",
    "Épaule gauche",
    "Épaule droite",
    "Coude gauche",
    "Coude droit",
    "Poignet gauche",
    "Poignet droit",
    "Hanche gauche",
    "Hanche droite",
    "Genou gauche",
    "Genou droit",
    "Cheville gauche",
    "Cheville droite",
)

# Écarts-types COCO utilisés dans l'OKS (documentation COCO).
COCO17_SIGMAS: Final[tuple[float, ...]] = (
    0.026,
    0.025,
    0.025,
    0.035,
    0.035,
    0.079,
    0.079,
    0.072,
    0.072,
    0.062,
    0.062,
    0.107,
    0.107,
    0.087,
    0.087,
    0.089,
    0.089,
)
