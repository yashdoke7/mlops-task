"""
Unit tests — run with: pytest tests/ -v
"""
import json
import numpy as np
import pandas as pd
import pytest
from io import StringIO
from pathlib import Path

from src.config   import load_config
from src.pipeline import load_dataset, compute_rolling_mean, compute_signal
from src.metrics  import build_success_metrics, build_error_metrics


# ── helpers ──────────────────────────────────────────────────────
def make_csv(tmp_path, content: str, filename="data.csv") -> Path:
    p = tmp_path / filename
    p.write_text(content)
    return p

VALID_CSV = "timestamp,open,high,low,close,volume_btc,volume_usd\n" + "\n".join(
    f"2024-01-01 00:0{i}:00,{44900+i},{44950+i},{44850+i},{44900+i+0.5},1.0,50000.0"
    for i in range(8)
)

# ── Config tests ──────────────────────────────────────────────────
def test_load_config_valid(tmp_path):
    cfg = tmp_path / "config.yaml"
    cfg.write_text("seed: 42\nwindow: 5\nversion: 'v1'\n")
    config = load_config(cfg)
    assert config["seed"] == 42 and config["window"] == 5 and config["version"] == "v1"

def test_load_config_missing_field(tmp_path):
    cfg = tmp_path / "config.yaml"
    cfg.write_text("seed: 42\nwindow: 5\n")
    with pytest.raises(KeyError, match="version"):
        load_config(cfg)

def test_load_config_wrong_type(tmp_path):
    cfg = tmp_path / "config.yaml"
    cfg.write_text("seed: not_an_int\nwindow: 5\nversion: 'v1'\n")
    with pytest.raises(TypeError):
        load_config(cfg)

def test_load_config_file_not_found():
    with pytest.raises(FileNotFoundError):
        load_config(Path("no_such_file.yaml"))

def test_load_config_invalid_window(tmp_path):
    cfg = tmp_path / "config.yaml"
    cfg.write_text("seed: 42\nwindow: 0\nversion: 'v1'\n")
    with pytest.raises(ValueError, match="window"):
        load_config(cfg)


# ── Dataset tests ─────────────────────────────────────────────────
def test_load_dataset_missing_file():
    with pytest.raises(FileNotFoundError):
        load_dataset(Path("no_such_file.csv"))

def test_load_dataset_missing_close_column(tmp_path):
    p = make_csv(tmp_path, "open,high,low,volume\n1,2,0,100\n")
    with pytest.raises(ValueError, match="close"):
        load_dataset(p)

def test_load_dataset_empty_rows(tmp_path):
    p = make_csv(tmp_path, "close\n")
    with pytest.raises(ValueError, match="empty"):
        load_dataset(p)

def test_load_dataset_blank_file(tmp_path):
    p = make_csv(tmp_path, "")
    with pytest.raises(ValueError):
        load_dataset(p)

def test_load_dataset_valid(tmp_path):
    p = make_csv(tmp_path, VALID_CSV)
    df = load_dataset(p)
    assert "close" in df.columns and len(df) == 8

def test_load_dataset_outer_quoted_csv(tmp_path):
    """Simulates the actual data.csv quoting style."""
    lines = [f'"{line}"' for line in VALID_CSV.split("\n")]
    p = make_csv(tmp_path, "\n".join(lines))
    df = load_dataset(p)
    assert "close" in df.columns and len(df) == 8


# ── Pipeline tests ────────────────────────────────────────────────
def test_rolling_mean_nan_count():
    df = pd.DataFrame({"close": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0]})
    result = compute_rolling_mean(df, window=3)
    assert result["rolling_mean"].isna().sum() == 2
    assert result["rolling_mean"].iloc[2] == pytest.approx(2.0)

def test_signal_logic():
    df = pd.DataFrame({
        "close":        [1.0, 2.0, 3.0, 4.0, 2.0],
        "rolling_mean": [np.nan, np.nan, 2.0, 3.0, 4.0],
    })
    result = compute_signal(df)
    assert result["signal"].dropna().astype(int).tolist() == [1, 1, 0]

def test_signal_nan_rows_excluded():
    df = pd.DataFrame({
        "close":        [1.0, 2.0, 3.0],
        "rolling_mean": [np.nan, np.nan, 2.0],
    })
    assert compute_signal(df)["signal"].isna().sum() == 2

def test_determinism():
    closes = [float(i % 10) + 0.5 for i in range(100)]
    def run(seed):
        np.random.seed(seed)
        df = pd.DataFrame({"close": closes})
        df = compute_rolling_mean(df, window=5)
        df = compute_signal(df)
        return build_success_metrics("v1", seed, df, 0.0)["value"]
    assert run(42) == run(42)


# ── Metrics tests ─────────────────────────────────────────────────
def test_success_metrics_keys():
    df = pd.DataFrame({
        "close":        [1.0, 2.0, 3.0, 4.0, 5.0],
        "rolling_mean": [np.nan, np.nan, 2.0, 3.0, 4.0],
        "signal":       [np.nan, np.nan, 1.0, 1.0, 1.0],
    })
    m = build_success_metrics("v1", 42, df, 50.0)
    assert m["status"] == "success"
    assert m["rows_processed"] == 5
    assert m["metric"] == "signal_rate"
    assert 0.0 <= m["value"] <= 1.0

def test_error_metrics_keys():
    m = build_error_metrics("v1", "something went wrong")
    assert m["status"] == "error" and "error_message" in m
