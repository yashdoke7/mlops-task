import yaml
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

REQUIRED_FIELDS = {
    "seed": int,
    "window": int,
    "version": str,
}


def load_config(config_path: Path) -> dict:
    """Load and validate YAML config file."""
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")

    with open(config_path, "r") as f:
        config = yaml.safe_load(f)

    if not isinstance(config, dict):
        raise ValueError("Config must be a YAML mapping (key-value pairs).")

    for field, expected_type in REQUIRED_FIELDS.items():
        if field not in config:
            raise KeyError(f"Missing required config field: '{field}'")
        if not isinstance(config[field], expected_type):
            raise TypeError(
                f"Config field '{field}' must be {expected_type.__name__}, "
                f"got {type(config[field]).__name__}."
            )

    if config["window"] < 1:
        raise ValueError(f"Config 'window' must be >= 1, got {config['window']}.")

    logger.info(
        f"Config loaded and validated — "
        f"seed={config['seed']}, window={config['window']}, version={config['version']}"
    )
    return config
