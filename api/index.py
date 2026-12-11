import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from hosted import PrivateBlob, hosted_app

app = hosted_app(PrivateBlob())
