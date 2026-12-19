import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
API_DIR = ROOT / "services" / "api"
RESULTS_DIR = ROOT / "docs" / "eval"

if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))
