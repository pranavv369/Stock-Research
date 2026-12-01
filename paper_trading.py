
from pathlib import Path
import pandas as pd

TRADING_COST = 0.005

REPORTS = Path(__file__).resolve().parent / "reports"
HISTORY = REPORTS / "paper_history.csv"

COLUMNS = [
    "Stock",
    "Category",
    "Horizon",
    "SignalDate",
    "HistoricalWinRate",
    "EntryDate",
    "EntryPrice",
    "ExitDate",
    "ExitPrice",
    "NetReturn",
    "Status",
    "Result"
]


def load_history():

    if HISTORY.exists():
        return pd.read_csv(HISTORY)

    return pd.DataFrame(columns=COLUMNS)


def save_history(history):

    REPORTS.mkdir(parents=True, exist_ok=True)

    temporary = HISTORY.with_suffix(".tmp")

    history.to_csv(temporary, index=False)

    temporary.replace(HISTORY)


def register_signals(results):

    history = load_history()
    new_rows = []

    existing = set(
        zip(
            history["Stock"],
            history["Category"],
            history["SignalDate"]
        )
    )

    for result in results:

        signal_date = str(
            pd.Timestamp(result["DataDate"]).date()
        )

        key = (
            result["Stock"],
            result["Category"],
            signal_date
        )

        if key in existing:
            continue

        new_rows.append({
            "Stock": result["Stock"],
            "Category": result["Category"],
            "Horizon": result["Horizon"],
            "SignalDate": signal_date,
            "HistoricalWinRate":
                result["HistoricalWinRate"],
            "EntryDate": None,
            "EntryPrice": None,
            "ExitDate": None,
            "ExitPrice": None,
            "NetReturn": None,
            "Status": "PENDING",
            "Result": None
        })

        existing.add(key)

    if new_rows:

        history = pd.concat(
            [history, pd.DataFrame(new_rows)],
            ignore_index=True
        )

        save_history(history)

    return len(new_rows)


def update_paper_trades(price_data):

    history = load_history()

    if history.empty:
        return history

    for i, trade in history.iterrows():

        if trade["Status"] == "CLOSED":
            continue

        symbol = trade["Stock"]

        df = price_data.get(symbol)

        if df is None:
            df = price_data.get(symbol + ".NS")

        if df is None or df.empty:
            continue

        df = df.copy().sort_index()

        df.index = pd.to_datetime(df.index)

        if df.index.tz is not None:
            df.index = df.index.tz_localize(None)

        df.index = df.index.normalize()

        df = df[
            ~df.index.duplicated(keep="last")
        ]

        signal_date = pd.Timestamp(
            trade["SignalDate"]
        ).normalize()

        if signal_date not in df.index:
            continue

        future = df.loc[df.index > signal_date]

        if future.empty:
            continue

        horizon = int(trade["Horizon"])

        entry_date = future.index[0]
        entry_price = float(
            future.iloc[0]["Open"]
        )

        if pd.isna(entry_price) or entry_price <= 0:
            continue

        history.at[i, "EntryDate"] = str(
            entry_date.date()
        )

        history.at[i, "EntryPrice"] = round(
            entry_price, 2
        )

        history.at[i, "Status"] = "OPEN"

        if len(future) < horizon:
            continue

        exit_date = future.index[horizon - 1]

        exit_price = float(
            future.iloc[horizon - 1]["Close"]
        )

        if pd.isna(exit_price) or exit_price <= 0:
            continue

        net_return = (
            exit_price / entry_price
            - 1
            - TRADING_COST
        ) * 100

        history.at[i, "ExitDate"] = str(
            exit_date.date()
        )

        history.at[i, "ExitPrice"] = round(
            exit_price, 2
        )

        history.at[i, "NetReturn"] = round(
            net_return, 4
        )

        history.at[i, "Status"] = "CLOSED"

        if net_return > 0:
            result = "PROFIT"
        elif net_return < 0:
            result = "LOSS"
        else:
            result = "BREAKEVEN"

        history.at[i, "Result"] = result

    save_history(history)

    return history


def performance_summary():

    history = load_history()

    categories = [
        "INTRADAY",
        "SHORT TERM",
        "SWING",
        "LONG TERM"
    ]

    summary = []

    for category in categories:

        group = history[
            history["Category"] == category
        ]

        closed = group[
            group["Status"] == "CLOSED"
        ]

        total = len(closed)

        wins = int(
            (closed["Result"] == "PROFIT").sum()
        )

        losses = int(
            (closed["Result"] == "LOSS").sum()
        )

        breakeven = int(
            (closed["Result"] == "BREAKEVEN").sum()
        )

        returns = pd.to_numeric(
            closed["NetReturn"],
            errors="coerce"
        )

        summary.append({
            "Category": category,
            "TotalSignals": len(group),
            "PendingTrades": int(
                (group["Status"] == "PENDING").sum()
            ),
            "OpenTrades": int(
                (group["Status"] == "OPEN").sum()
            ),
            "CompletedTrades": total,
            "ProfitableTrades": wins,
            "LosingTrades": losses,
            "BreakevenTrades": breakeven,
            "ObservedWinRate": (
                round(wins / total * 100, 2)
                if total else None
            ),
            "AverageNetReturn": (
                round(float(returns.mean()), 2)
                if total else None
            ),
            "BestReturn": (
                round(float(returns.max()), 2)
                if total else None
            ),
            "WorstReturn": (
                round(float(returns.min()), 2)
                if total else None
            )
        })

    REPORTS.mkdir(parents=True, exist_ok=True)

    pd.DataFrame(summary).to_csv(
        REPORTS / "performance_summary.csv",
        index=False
    )

    return summary
