"""The numbers and names painted into the picture: all of it from one file,
art/data.json (or the file named in ART_DATA)."""
import json
import os
from pathlib import Path

PATH = Path(__file__).resolve().parents[1] / "data.json"


def load():
    return json.loads(Path(os.environ.get("ART_DATA") or PATH).read_text(encoding="utf-8"))
