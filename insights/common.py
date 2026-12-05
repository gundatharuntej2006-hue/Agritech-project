import json
from math import isfinite
from pathlib import Path
from tempfile import TemporaryDirectory


ARTIFACTS = Path(__file__).resolve().parents[1] / "artifacts"
BASELINE_YEARS = (2011, 2020)
COMBINED_SCENARIO = "T+2,P-20"
SCENARIOS = {
    "T+1": (1, 0),
    "T+2": (2, 0),
    "P-20": (0, -20),
    "P+20": (0, 20),
    COMBINED_SCENARIO: (2, -20),
}


def read_json(path):
    with path.open(encoding="utf-8") as source:
        return json.load(source)


def write_artifact(path, write):
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as directory:
        temporary = Path(directory) / path.name
        write(temporary)
        temporary.replace(path)


def write_json(path, payload):
    content = json.dumps(payload, ensure_ascii=False, allow_nan=False, indent=2) + "\n"
    write_artifact(path, lambda temporary: temporary.write_text(content, encoding="utf-8"))


def finite_number(value):
    return float(value) if value is not None and isfinite(value) else None


def reliable_crops(metrics):
    return {
        item["crop"] for item in metrics["per_crop"]
        if item["ci"][0] is not None and item["ci"][0] > 0
    }
