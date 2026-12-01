"""Aggregate evaluation reports across all 4 ML model families and generate summary metrics."""

import json
from typing import Any, Dict

from backend.app.utils.logger import get_logger
from ml.config import ARTIFACTS_DIR

logger = get_logger("agrilink.evaluate_models")


def generate_evaluation_summary() -> Dict[str, Any]:
    """Consolidate saved metrics JSON files into a single evaluation report."""
    summary: Dict[str, Any] = {}
    for name, fname in [
        ("price_forecasting", "price_metrics.json"),
        ("demand_arrivals_forecasting", "demand_metrics.json"),
        ("spoilage_prediction", "spoilage_metrics.json"),
        ("credit_risk_scoring", "credit_metrics.json"),
    ]:
        path = ARTIFACTS_DIR / fname
        if path.exists():
            with open(path, "r", encoding="utf-8") as f:
                summary[name] = json.load(f)

    out_path = ARTIFACTS_DIR / "evaluation_summary.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    logger.info("Consolidated model evaluation summary written to %s", out_path)
    return summary


if __name__ == "__main__":
    report = generate_evaluation_summary()
    print(json.dumps(report, indent=2)[:1800])
