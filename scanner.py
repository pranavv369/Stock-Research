
from pathlib import Path
from datetime import datetime
import fcntl
import pandas as pd

from indicators import calculate_indicators
from model import analyse_stock, TIMEFRAMES
from paper_trading import (
    register_signals,
    update_paper_trades,
    performance_summary
)

BASE = Path(__file__).resolve().parent
DATA = BASE / "data"
REPORTS = BASE / "reports"

TOP_N = 20


def main():

    DATA.mkdir(exist_ok=True)
    REPORTS.mkdir(exist_ok=True)

    files = sorted(DATA.glob("*.csv"))

    if not files:
        print("No historical CSV data available.")
        return

    results = []
    price_data = {}

    print("=" * 65)
    print("NSE RESEARCH ENGINE V2")
    print("PAPER TRADING ONLY")
    print("=" * 65)

    for i, file in enumerate(files, start=1):

        symbol = file.stem

        print(
            f"[{i}/{len(files)}] Analysing {symbol}",
            flush=True
        )

        try:

            df = pd.read_csv(
                file,
                index_col="Date",
                parse_dates=True
            ).sort_index()

            required = [
                "Open", "High", "Low",
                "Close", "Volume"
            ]

            df = df[required].apply(
                pd.to_numeric,
                errors="coerce"
            ).dropna()

            df = df[
                ~df.index.duplicated(keep="last")
            ]

            if df.empty:
                continue

            price_data[symbol] = df

            df = calculate_indicators(df)

            for category, horizon in TIMEFRAMES.items():

                result = analyse_stock(
                    symbol,
                    df,
                    category,
                    horizon
                )

                if result is not None:
                    results.append(result)

        except Exception as error:

            print(f"Skipped {symbol}: {error}")

    update_paper_trades(price_data)

    if not results:
        print("Insufficient historical data.")
        return

    table = pd.DataFrame(results)

    selected = []

    for category in TIMEFRAMES:

        group = table[
            table["Category"] == category
        ].sort_values("Stock").head(TOP_N)

        print("\n" + "=" * 65)
        print(category + " - RESEARCH")
        print("=" * 65)

        if group.empty:
            print("Insufficient data.")
            continue

        columns = [
            "Stock",
            "Price",
            "HistoricalWinRate",
            "AverageNetReturn",
            "Samples",
            "ModelAccuracy"
        ]

        print(
            group[columns].to_string(index=False)
        )

        selected.extend(
            group.to_dict("records")
        )

    register_signals(selected)

    timestamp = datetime.now().strftime(
        "%Y-%m-%d_%H-%M-%S"
    )

    output = REPORTS / f"scan_{timestamp}.csv"

    table.to_csv(output, index=False)

    summary = performance_summary()

    print("\nPAPER TRADING PERFORMANCE")
    print(
        pd.DataFrame(summary).to_string(index=False)
    )

    print("\nReport saved:", output)
    print("SCAN COMPLETED")


if __name__ == "__main__":

    with open(BASE / "scanner.lock", "a") as lock:

        try:

            fcntl.flock(
                lock,
                fcntl.LOCK_EX | fcntl.LOCK_NB
            )

        except BlockingIOError:

            print("Another scanner is already running.")

        else:

            main()
