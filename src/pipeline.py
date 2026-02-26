import numpy as np
import pandas as pd
import logging
from io import StringIO
from pathlib import Path

logger = logging.getLogger(__name__)


def _read_csv_robust(input_path: Path) -> pd.DataFrame:
    """
    Read CSV where every row may be wrapped in outer double-quotes, e.g.:
      "timestamp,open,high,low,close,volume_btc,volume_usd"
      "2024-01-01 00:00:00,44910.83,..."
    Strips those outer quotes then parses normally.
    Falls back to plain pd.read_csv if the result is single-column.
    """
    with open(input_path, "r", encoding="utf-8") as fh:
        raw_lines = fh.readlines()

    if not raw_lines:
        raise pd.errors.EmptyDataError("File is completely empty.")

    clean_lines = []
    for line in raw_lines:
        s = line.strip()
        if s.startswith('"') and s.endswith('"'):
            s = s[1:-1]
        clean_lines.append(s)

    df_clean = pd.read_csv(StringIO("\n".join(clean_lines)))
    if len(df_clean.columns) > 1:
        return df_clean

    # fallback: plain read (already-standard CSV)
    return pd.read_csv(input_path)


def load_dataset(input_path: Path) -> pd.DataFrame:
    """Load and validate OHLCV CSV. Raises descriptive errors on bad input."""
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    try:
        df = _read_csv_robust(input_path)
    except pd.errors.EmptyDataError:
        raise ValueError("Input CSV is empty or has no parseable data.")
    except Exception as e:
        raise ValueError(f"Failed to parse CSV: {e}")

    if df.empty:
        raise ValueError("Input CSV is empty (no rows after header).")

    if "close" not in df.columns:
        raise ValueError(
            f"Required column 'close' not found. "
            f"Columns present: {list(df.columns)}"
        )

    logger.info(f"Dataset loaded — {len(df)} rows, columns: {list(df.columns)}")
    return df


def compute_rolling_mean(df: pd.DataFrame, window: int) -> pd.DataFrame:
    """
    Compute rolling mean on close with min_periods=window.
    First (window-1) rows produce NaN and are excluded from signal computation.
    """
    df = df.copy()
    df["rolling_mean"] = df["close"].rolling(window=window, min_periods=window).mean()
    nan_count = int(df["rolling_mean"].isna().sum())
    logger.info(
        f"Rolling mean computed — window={window}, "
        f"NaN rows (excluded from signal): {nan_count}, "
        f"valid rows: {len(df) - nan_count}"
    )
    return df


def compute_signal(df: pd.DataFrame) -> pd.DataFrame:
    """
    Binary signal: 1 if close > rolling_mean, else 0.
    NaN-mean rows receive NaN signal (not counted in signal_rate).
    """
    df = df.copy()
    valid_mask = df["rolling_mean"].notna()
    df["signal"] = np.nan
    df.loc[valid_mask, "signal"] = (
        df.loc[valid_mask, "close"] > df.loc[valid_mask, "rolling_mean"]
    ).astype(int)

    valid_count = int(valid_mask.sum())
    signal_ones  = int(df.loc[valid_mask, "signal"].sum())
    signal_zeros = valid_count - signal_ones

    logger.info(
        f"Signal generated — valid rows: {valid_count}, "
        f"signal=1: {signal_ones}, signal=0: {signal_zeros}"
    )
    return df
