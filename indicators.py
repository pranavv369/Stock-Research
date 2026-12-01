
import numpy as np
import pandas as pd


def calculate_indicators(df):
    df = df.copy()

    close = df["Close"]
    high = df["High"]
    low = df["Low"]
    volume = df["Volume"]

    # Exponential moving averages
    for period in [9, 20, 50, 200]:
        df[f"EMA_{period}"] = close.ewm(
            span=period, adjust=False
        ).mean()

    # Simple moving averages
    df["SMA_20"] = close.rolling(20).mean()
    df["SMA_50"] = close.rolling(50).mean()

    # RSI
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.ewm(alpha=1/14, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1/14, adjust=False).mean()

    rs = avg_gain / avg_loss.replace(0, np.nan)
    df["RSI"] = 100 - (100 / (1 + rs))
    df.loc[(avg_loss == 0) & (avg_gain > 0), "RSI"] = 100
    df.loc[(avg_loss == 0) & (avg_gain == 0), "RSI"] = 50

    # MACD
    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()

    df["MACD"] = ema12 - ema26
    df["MACD_SIGNAL"] = df["MACD"].ewm(
        span=9, adjust=False
    ).mean()

    df["MACD_HIST"] = df["MACD"] - df["MACD_SIGNAL"]

    # Volume analysis
    df["AVG_VOLUME"] = volume.rolling(20).mean()
    df["VOLUME_RATIO"] = volume / df["AVG_VOLUME"]

    # Historical returns
    for period in [1, 5, 20, 60, 252]:
        df[f"RETURN_{period}"] = close.pct_change(period)

    # Volatility
    df["VOLATILITY"] = close.pct_change().rolling(20).std()

    # Average True Range
    tr = pd.concat([
        high - low,
        (high - close.shift(1)).abs(),
        (low - close.shift(1)).abs()
    ], axis=1).max(axis=1)

    df["ATR"] = tr.rolling(14).mean()

    # Bollinger Bands
    std = close.rolling(20).std()

    df["BB_UPPER"] = df["SMA_20"] + 2 * std
    df["BB_LOWER"] = df["SMA_20"] - 2 * std

    # Historical support and resistance
    df["SUPPORT"] = low.shift(1).rolling(20).min()
    df["RESISTANCE"] = high.shift(1).rolling(20).max()

    # Breakout distance
    df["BREAKOUT_GAP"] = (
        close / df["RESISTANCE"]
    ) - 1

    # Historical opening gap
    df["OPENING_GAP"] = (
        df["Open"] / close.shift(1)
    ) - 1

    return df.replace([np.inf, -np.inf], np.nan)
