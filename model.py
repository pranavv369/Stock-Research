
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

TRADING_COST = 0.005

TIMEFRAMES = {
    "INTRADAY": 1,
    "SHORT TERM": 5,
    "SWING": 20,
    "LONG TERM": 252
}

FEATURES = [
    "RSI",
    "MACD",
    "MACD_SIGNAL",
    "MACD_HIST",
    "VOLUME_RATIO",
    "RETURN_1",
    "RETURN_5",
    "RETURN_20",
    "RETURN_60",
    "RETURN_252",
    "VOLATILITY",
    "BREAKOUT_GAP",
    "OPENING_GAP"
]


def create_model():
    return RandomForestClassifier(
        n_estimators=100,
        max_depth=8,
        min_samples_leaf=20,
        random_state=42,
        n_jobs=1
    )


def analyse_stock(symbol, df, category, horizon):

    df = df.copy().sort_index()

    # Simulated entry and exit prices
    df["ENTRY"] = df["Open"].shift(-1)
    df["EXIT"] = df["Close"].shift(-horizon)

    df["FUTURE_RETURN"] = (
        df["EXIT"] / df["ENTRY"]
    ) - 1 - TRADING_COST

    df["TARGET"] = (
        df["FUTURE_RETURN"] > 0
    ).astype(int)

    dataset = df.dropna(
        subset=FEATURES + ["FUTURE_RETURN"]
    )

    if len(dataset) < 400:
        return None

    # Chronological training and testing
    split = int(len(dataset) * 0.75)
    train_end = split - horizon

    if train_end < 250:
        return None

    train = dataset.iloc[:train_end]
    test = dataset.iloc[split:]

    if len(test) < 50:
        return None

    if train["TARGET"].nunique() < 2:
        return None

    model = create_model()

    model.fit(
        train[FEATURES],
        train["TARGET"]
    )

    probabilities = model.predict_proba(
        test[FEATURES]
    )[:, 1]

    latest = df.dropna(subset=FEATURES).tail(1)

    if latest.empty:
        return None

    if latest.index[-1] != df.index[-1]:
        return None

    raw_probability = float(
        model.predict_proba(
            latest[FEATURES]
        )[0, 1]
    )

    # Find similar historical model predictions
    mask = (
        np.abs(probabilities - raw_probability)
        <= 0.10
    )

    similar = test.loc[mask]

    if len(similar) < 30:
        return None

    returns = similar["FUTURE_RETURN"]

    win_rate = (returns > 0).mean() * 100
    average_return = returns.mean() * 100
    median_return = returns.median() * 100
    downside = returns.quantile(0.10) * 100

    predictions = (probabilities >= 0.5).astype(int)

    accuracy = (
        predictions == test["TARGET"].to_numpy()
    ).mean() * 100

    baseline = max(
        test["TARGET"].mean(),
        1 - test["TARGET"].mean()
    ) * 100

    # Probability prediction error
    brier_score = np.mean(
        (probabilities - test["TARGET"].to_numpy()) ** 2
    )

    last = latest.iloc[0]

    # Technical trend description
    if last["Close"] > last["EMA_50"]:
        trend = "Above EMA 50"
    else:
        trend = "Below EMA 50"

    return {
        "Stock": symbol.replace(".NS", ""),
        "Category": category,
        "Horizon": horizon,
        "Price": round(float(last["Close"]), 2),
        "HistoricalWinRate": round(win_rate, 2),
        "AverageNetReturn": round(average_return, 2),
        "MedianReturn": round(median_return, 2),
        "Downside": round(downside, 2),
        "Samples": len(similar),
        "ModelAccuracy": round(accuracy, 2),
        "BaselineAccuracy": round(baseline, 2),
        "AccuracyAdvantage": round(accuracy - baseline, 2),
        "RawModelProbability": round(raw_probability * 100, 2),
        "BrierScore": round(float(brier_score), 4),
        "TechnicalTrend": trend,
        "RSI": round(float(last["RSI"]), 2),
        "Support": round(float(last["SUPPORT"]), 2),
        "Resistance": round(float(last["RESISTANCE"]), 2),
        "DataDate": str(latest.index[-1]),
        "Mode": "PAPER RESEARCH"
    }
