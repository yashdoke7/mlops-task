import argparse
import json
import logging
import sys
import time
import numpy as np
from pathlib import Path

from src.config   import load_config
from src.pipeline import load_dataset, compute_rolling_mean, compute_signal
from src.metrics  import build_success_metrics, build_error_metrics, write_metrics


def setup_logging(log_file: Path) -> None:
    fmt      = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
    datefmt  = "%Y-%m-%dT%H:%M:%S"
    handlers = [
        logging.FileHandler(log_file, mode="w", encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ]
    logging.basicConfig(level=logging.INFO, format=fmt, datefmt=datefmt, handlers=handlers)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="MLOps batch signal pipeline")
    parser.add_argument("--input",    type=Path, required=True, help="Path to input data CSV")
    parser.add_argument("--config",   type=Path, required=True, help="Path to YAML config")
    parser.add_argument("--output",   type=Path, required=True, help="Path to output metrics JSON")
    parser.add_argument("--log-file", type=Path, required=True, dest="log_file",
                        help="Path to log file")
    return parser.parse_args()


def main() -> None:
    args       = parse_args()
    setup_logging(args.log_file)
    logger     = logging.getLogger("run")
    version    = "v1"          # fallback if config fails
    start_time = time.perf_counter()

    logger.info("=" * 60)
    logger.info("Job started")
    logger.info(
        f"Args — input={args.input}, config={args.config}, "
        f"output={args.output}, log={args.log_file}"
    )

    try:
        # Step 1: Load + validate config
        config  = load_config(args.config)
        version = config["version"]
        seed    = config["seed"]
        window  = config["window"]

        # Step 2: Set seed before any data operations
        np.random.seed(seed)
        logger.info(f"Random seed set — numpy.random.seed({seed})")

        # Step 3: Load + validate dataset
        df = load_dataset(args.input)

        # Step 4: Compute rolling mean
        df = compute_rolling_mean(df, window)

        # Step 5: Generate binary signal
        df = compute_signal(df)

        # Step 6: Build + write metrics
        elapsed_ms = (time.perf_counter() - start_time) * 1000
        metrics    = build_success_metrics(version, seed, df, elapsed_ms)
        write_metrics(metrics, args.output)

        logger.info("Job completed successfully")
        logger.info("=" * 60)
        print(json.dumps(metrics, indent=2))
        sys.exit(0)

    except Exception as exc:
        elapsed_ms = (time.perf_counter() - start_time) * 1000
        logger.error(f"Job failed after {int(elapsed_ms)}ms: {exc}", exc_info=True)
        error_metrics = build_error_metrics(version, str(exc))
        write_metrics(error_metrics, args.output)
        logger.info("Error metrics written.")
        logger.info("=" * 60)
        print(json.dumps(error_metrics, indent=2))
        sys.exit(1)


if __name__ == "__main__":
    main()
