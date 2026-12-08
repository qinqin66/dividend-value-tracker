
# ============================================================
# tracker.py
# CSIndex Dividend / Shanghai Composite Ratio Tracker
# ============================================================

import json
import time
import logging
import argparse
from pathlib import Path
from datetime import datetime, date, timezone

import requests
import pandas as pd
import numpy as np


# ------------------------------------------------------------
# Configuration
# ------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

DATA_FILE = DATA_DIR / "daily_data.csv"
META_FILE = DATA_DIR / "metadata.json"

BASELINE_START = "2010-01-01"
BASELINE_END = "2026-12-04"

INDEX_CONFIG = {
    "000001": {
        "name": "上证指数",
        "column": "shanghai_close"
    },
    "000922": {
        "name": "中证红利",
        "column": "dividend_close"
    }
}

API_URL = (
    "https://www.csindex.com.cn/"
    "csindex-home/perf/index-perf"
)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 Chrome/120 Safari/537.36"
    ),
    "Referer": "https://www.csindex.com.cn/",
    "Accept": "application/json, text/plain, */*"
}

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)

logger = logging.getLogger(__name__)


# ------------------------------------------------------------
# Fetch official CSIndex data
# ------------------------------------------------------------

def fetch_index(
    index_code,
    start_date=BASELINE_START,
    end_date=None,
    retries=4
):

    if end_date is None:
        end_date = date.today().strftime("%Y-%m-%d")

    params = {
        "indexCode": index_code,
        "startDate": start_date.replace("-", ""),
        "endDate": end_date.replace("-", "")
    }

    session = requests.Session()
    session.headers.update(HEADERS)

    for attempt in range(retries):

        try:

            response = session.get(
                API_URL,
                params=params,
                timeout=45
            )

            response.raise_for_status()

            result = response.json()

            if not isinstance(result, dict):
                raise ValueError("Unexpected API response.")

            if "data" not in result:
                raise ValueError(
                    f"Missing data field: {result}"
                )

            raw = result["data"]

            if not raw:
                raise ValueError(
                    f"No data returned for {index_code}"
                )

            # Official API normally returns positional rows:
            # 0: Date
            # 9: Close
            #
            # Also support dictionary rows in case API changes.

            records = []

            for row in raw:

                if isinstance(row, dict):

                    dt = (
                        row.get("日期")
                        or row.get("tradeDate")
                        or row.get("date")
                    )

                    close = (
                        row.get("收盘")
                        or row.get("close")
                    )

                elif isinstance(row, (list, tuple)):

                    if len(row) <= 9:
                        continue

                    dt = row[0]
                    close = row[9]

                else:
                    continue

                dt = pd.to_datetime(
                    dt,
                    errors="coerce"
                )

                close = pd.to_numeric(
                    close,
                    errors="coerce"
                )

                if pd.isna(dt) or pd.isna(close):
                    continue

                if close <= 0:
                    continue

                records.append({
                    "date": dt.normalize(),
                    "close": float(close)
                })

            df = pd.DataFrame(records)

            if df.empty:
                raise ValueError(
                    f"No valid observations for {index_code}"
                )

            df = (
                df.drop_duplicates(
                    subset="date",
                    keep="last"
                )
                .sort_values("date")
                .reset_index(drop=True)
            )

            df = df.rename(
                columns={
                    "close":
                    INDEX_CONFIG[index_code]["column"]
                }
            )

            logger.info(
                "%s: %s observations, latest %s",
                INDEX_CONFIG[index_code]["name"],
                len(df),
                df["date"].max().date()
            )

            return df

        except Exception as error:

            logger.warning(
                "%s attempt %s/%s failed: %s",
                index_code,
                attempt + 1,
                retries,
                error
            )

            if attempt < retries - 1:
                time.sleep(2 ** attempt)

    raise RuntimeError(
        f"Unable to download index {index_code}"
    )


# ------------------------------------------------------------
# Download both indices and calculate ratio
# ------------------------------------------------------------

def download_all():

    logger.info("Starting CSIndex data download.")

    shanghai = fetch_index("000001")
    dividend = fetch_index("000922")

    # Only retain common trading dates.
    df = pd.merge(
        shanghai,
        dividend,
        on="date",
        how="inner"
    )

    df = df.sort_values("date").reset_index(drop=True)

    # Daily close ratio.
    df["ratio"] = (
        df["dividend_close"] /
        df["shanghai_close"]
    )

    df = df.replace(
        [np.inf, -np.inf],
        np.nan
    )

    df = df.dropna(
        subset=[
            "shanghai_close",
            "dividend_close",
            "ratio"
        ]
    )

    df = df[
        (df["shanghai_close"] > 0) &
        (df["dividend_close"] > 0)
    ]

    return df


# ------------------------------------------------------------
# Save data
# ------------------------------------------------------------

def save_data(df):

    DATA_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    df = df.copy()

    df["date"] = pd.to_datetime(
        df["date"]
    ).dt.strftime("%Y-%m-%d")

    df.to_csv(
        DATA_FILE,
        index=False,
        encoding="utf-8-sig",
        float_format="%.8f"
    )

    metadata = {

        "source": API_URL,

        "indices": {
            code: config["name"]
            for code, config in INDEX_CONFIG.items()
        },

        "baseline_start": BASELINE_START,

        "baseline_end": BASELINE_END,

        "last_update_utc": datetime.now(
            timezone.utc
        ).isoformat(),

        "latest_market_date": str(
            df["date"].max()
        ),

        "total_observations": int(len(df))

    }

    with open(
        META_FILE,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            metadata,
            f,
            ensure_ascii=False,
            indent=4
        )

    logger.info(
        "Saved %s records.",
        len(df)
    )

    logger.info(
        "Latest market date: %s",
        metadata["latest_market_date"]
    )


# ------------------------------------------------------------
# Load historical data
# ------------------------------------------------------------

def load_data():

    if not DATA_FILE.exists():

        return pd.DataFrame(
            columns=[
                "date",
                "shanghai_close",
                "dividend_close",
                "ratio"
            ]
        )

    df = pd.read_csv(
        DATA_FILE,
        parse_dates=["date"]
    )

    df = (
        df.drop_duplicates("date", keep="last")
        .sort_values("date")
        .reset_index(drop=True)
    )

    return df


# ------------------------------------------------------------
# Fixed historical percentile
# ------------------------------------------------------------

def calculate_fixed_percentile(df):

    result = df.copy()

    baseline = result.loc[
        result["date"].between(
            BASELINE_START,
            BASELINE_END
        ),
        "ratio"
    ].dropna().to_numpy()

    if len(baseline) == 0:

        raise ValueError(
            "Fixed baseline dataset is empty."
        )

    # ECDF: percentage of baseline observations
    # smaller than or equal to the current ratio.

    result["fixed_percentile"] = np.searchsorted(
        np.sort(baseline),
        result["ratio"].to_numpy(),
        side="right"
    ) / len(baseline) * 100

    return result


# ------------------------------------------------------------
# Rolling historical percentile
# ------------------------------------------------------------

def calculate_rolling_percentile(
    df,
    years=5,
    min_observations=60
):

    result = df.copy()

    dates = pd.to_datetime(
        result["date"]
    ).to_numpy()

    ratios = result["ratio"].to_numpy(dtype=float)

    values = np.full(
        len(result),
        np.nan
    )

    for i in range(len(result)):

        current_date = pd.Timestamp(
            dates[i]
        )

        start_date = (
            current_date -
            pd.DateOffset(years=years)
        )

        # Strictly exclude current trading day.
        mask = (
            (result["date"] >= start_date) &
            (result["date"] < current_date)
        )

        historical = result.loc[
            mask,
            "ratio"
        ].dropna().to_numpy()

        if len(historical) < min_observations:
            continue

        values[i] = (
            np.searchsorted(
                np.sort(historical),
                ratios[i],
                side="right"
            ) / len(historical) * 100
        )

    result["rolling_percentile"] = values

    return result


# ------------------------------------------------------------
# Historical ratio thresholds
# ------------------------------------------------------------

def calculate_thresholds(
    df,
    start_date=BASELINE_START,
    end_date=BASELINE_END
):

    sample = df.loc[
        df["date"].between(
            start_date,
            end_date
        ),
        "ratio"
    ].dropna()

    quantiles = [
        0.05, 0.10, 0.20,
        0.40, 0.50, 0.60,
        0.80, 0.90, 0.95
    ]

    return sample.quantile(
        quantiles
    ).rename("ratio_threshold").to_frame()


# ------------------------------------------------------------
# Update entry point
# ------------------------------------------------------------

def update():

    df = download_all()

    if df.empty:
        raise RuntimeError("Downloaded dataset is empty.")

    df["date"] = pd.to_datetime(df["date"])

    baseline = df[
        df["date"].between(
            BASELINE_START,
            BASELINE_END
        )
    ]

    if baseline.empty:
        raise RuntimeError(
            "No data found in baseline period."
        )

    if df["date"].max() < pd.Timestamp(BASELINE_END):

        logger.warning(
            "Latest source date is earlier than baseline end."
        )

    save_data(df)

    return df


# ------------------------------------------------------------
# Main
# ------------------------------------------------------------

if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--update",
        action="store_true"
    )

    parser.add_argument(
        "--full",
        action="store_true"
    )

    args = parser.parse_args()

    if args.update or args.full:

        update()

    else:

        parser.print_help()

