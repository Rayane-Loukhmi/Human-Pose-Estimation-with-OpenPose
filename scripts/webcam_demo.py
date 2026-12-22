"""Lance la reconnaissance de posture en temps réel via la webcam.

Exemples :
    python scripts/webcam_demo.py
    python scripts/webcam_demo.py --model knn
    python scripts/webcam_demo.py --source data/videos/demo_posture.mp4 --no-display
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.realtime import main  # noqa: E402

if __name__ == "__main__":
    main()
