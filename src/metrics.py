import json
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


def build_success_metrics(version: str, seed: int, df, latency_ms: float) -> dict:
    """
    rows_processed = total rows in CSV.
    signal_rate    = mean of valid (non-NaN) signal values only.
    """
    rows_processed = len(df)
    valid_signals  = df["signal"].dropna()
    signal_rate    = round(float(valid_signals.mean()), 4)

    metrics = {
        "version":        version,
        "rows_processed": rows_processed,
        "metric":         "signal_rate",
        "value":          signal_rate,
        "latency_ms":     int(round(latency_ms)),
        "seed":           seed,
        "status":         "success",
    }
    logger.info(
        f"Metrics summary — rows_processed={rows_processed}, "
        f"signal_rate={signal_rate}, latency_ms={metrics['latency_ms']}"
    )
    return metrics


def build_error_metrics(version: str, error_message: str) -> dict:
    return {
        "version":       version,
        "status":        "error",
        "error_message": str(error_message),
    }


def write_metrics(metrics: dict, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(metrics, f, indent=2)
    logger.info(f"Metrics written to {output_path}")
