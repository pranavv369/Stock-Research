
import math
import yfinance as yf


SECTOR_INDICES = {
    "Technology": "^CNXIT",
    "Financial Services": "^CNXFIN",
    "Healthcare": "^CNXPHARMA",
    "Consumer Cyclical": "^CNXAUTO",
    "Consumer Defensive": "^CNXFMCG",
    "Energy": "^CNXENERGY",
    "Basic Materials": "^CNXMETAL",
    "Real Estate": "^CNXREALTY"
}


def safe_number(value):

    try:
        number = float(value)

        if math.isfinite(number):
            return round(number, 2)

    except (ValueError, TypeError):
        pass

    return None


def percentage(value):

    if value is None:
        return None

    try:
        return safe_number(float(value) * 100)

    except (ValueError, TypeError):
        return None


def get_fundamentals(symbol):

    if not symbol.endswith(".NS"):
        symbol += ".NS"

    try:

        stock = yf.Ticker(symbol)
        info = stock.info

        return {
            "CompanyName": info.get("longName"),
            "Sector": info.get("sector"),
            "Industry": info.get("industry"),

            "MarketCap": safe_number(
                info.get("marketCap")
            ),

            "PE_Ratio": safe_number(
                info.get("trailingPE")
            ),

            "ForwardPE": safe_number(
                info.get("forwardPE")
            ),

            "PB_Ratio": safe_number(
                info.get("priceToBook")
            ),

            "EPS": safe_number(
                info.get("trailingEps")
            ),

            "ROE": percentage(
                info.get("returnOnEquity")
            ),

            "ROA": percentage(
                info.get("returnOnAssets")
            ),

            "RevenueGrowth": percentage(
                info.get("revenueGrowth")
            ),

            "EarningsGrowth": percentage(
                info.get("earningsGrowth")
            ),

            "ProfitMargin": percentage(
                info.get("profitMargins")
            ),

            "DebtToEquity": safe_number(
                info.get("debtToEquity")
            ),

            "CurrentRatio": safe_number(
                info.get("currentRatio")
            ),

            "TotalDebt": safe_number(
                info.get("totalDebt")
            ),

            "TotalCash": safe_number(
                info.get("totalCash")
            ),

            "TotalRevenue": safe_number(
                info.get("totalRevenue")
            ),

            "FreeCashFlow": safe_number(
                info.get("freeCashflow")
            ),

            "52WeekHigh": safe_number(
                info.get("fiftyTwoWeekHigh")
            ),

            "52WeekLow": safe_number(
                info.get("fiftyTwoWeekLow")
            ),

            "FundamentalData": (
                "Available" if info else "Unavailable"
            )
        }

    except Exception:

        return {
            "CompanyName": symbol,
            "Sector": None,
            "Industry": None,
            "FundamentalData": "Unavailable"
        }


def get_index_performance(symbol):

    try:

        data = yf.Ticker(symbol).history(
            period="3mo",
            interval="1d"
        )

        close = data["Close"].dropna()

        if len(close) < 21:
            return {
                "Trend": "Unavailable"
            }

        latest = float(close.iloc[-1])

        return_1 = (
            latest / float(close.iloc[-2]) - 1
        ) * 100

        return_5 = (
            latest / float(close.iloc[-6]) - 1
        ) * 100

        return_20 = (
            latest / float(close.iloc[-21]) - 1
        ) * 100

        ema20 = float(
            close.ewm(span=20, adjust=False)
            .mean().iloc[-1]
        )

        trend = (
            "Above EMA 20"
            if latest > ema20
            else "Below EMA 20"
        )

        return {
            "Index": symbol,
            "Price": round(latest, 2),
            "Return1Day": round(return_1, 2),
            "Return5Days": round(return_5, 2),
            "Return20Days": round(return_20, 2),
            "Trend": trend,
            "DataDate": str(close.index[-1])
        }

    except Exception:

        return {
            "Index": symbol,
            "Trend": "Unavailable"
        }


def get_sector_performance(sector):

    index = SECTOR_INDICES.get(sector)

    if index is None:
        return {
            "Sector": sector,
            "Trend": "Unavailable"
        }

    result = get_index_performance(index)
    result["Sector"] = sector

    return result


def get_market_performance():

    indices = {
        "NIFTY 50": "^NSEI",
        "SENSEX": "^BSESN",
        "BANK NIFTY": "^NSEBANK",
        "INDIA VIX": "^INDIAVIX",
        "S&P 500": "^GSPC",
        "NASDAQ": "^IXIC",
        "DOW JONES": "^DJI",
        "NIKKEI 225": "^N225",
        "HANG SENG": "^HSI"
    }

    results = {}

    for name, symbol in indices.items():

        results[name] = get_index_performance(
            symbol
        )

    return results
