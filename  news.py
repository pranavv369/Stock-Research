
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import xml.etree.ElementTree as ET
import requests

POSITIVE_WORDS = [
    "growth", "profit rises", "surge",
    "strong earnings", "expansion",
    "new contract", "record profit",
    "upgrade", "approval", "recovery",
    "revenue rises", "beats estimates",
    "profit jumps", "new order"
]

NEGATIVE_WORDS = [
    "loss", "decline", "fraud",
    "investigation", "default",
    "weak earnings", "downgrade",
    "penalty", "debt crisis",
    "profit falls", "revenue falls",
    "bankruptcy", "regulatory action"
]


def analyse_sentiment(title):

    title = title.lower()

    positive = sum(
        word in title for word in POSITIVE_WORDS
    )

    negative = sum(
        word in title for word in NEGATIVE_WORDS
    )

    return positive - negative


def get_company_news(symbol, company_name=None):

    company = company_name or symbol.replace(".NS", "")

    try:

        response = requests.get(
            "https://news.google.com/rss/search",
            params={
                "q": f'"{company}" stock when:7d',
                "hl": "en-IN",
                "gl": "IN",
                "ceid": "IN:en"
            },
            timeout=15
        )

        response.raise_for_status()

        root = ET.fromstring(response.content)

        headlines = []
        seen = set()

        for item in root.findall("./channel/item"):

            title = item.findtext("title", "")
            link = item.findtext("link", "")
            published = item.findtext("pubDate", "")

            if not title or title.lower() in seen:
                continue

            try:
                date = parsedate_to_datetime(published)
                age = datetime.now(timezone.utc) - date

                if age.total_seconds() < 0:
                    continue

                if age.total_seconds() > 7 * 86400:
                    continue

            except (ValueError, TypeError):
                continue

            seen.add(title.lower())

            headlines.append({
                "Title": title,
                "Link": link,
                "Published": published,
                "Score": analyse_sentiment(title)
            })

            if len(headlines) >= 10:
                break

        if not headlines:

            return {
                "NewsSentiment": "Unavailable",
                "NewsScore": None,
                "NewsCount": 0,
                "Headlines": []
            }

        score = sum(
            news["Score"] for news in headlines
        )

        if score > 0:
            sentiment = "Positive"

        elif score < 0:
            sentiment = "Negative"

        else:
            sentiment = "Neutral"

        return {
            "NewsSentiment": sentiment,
            "NewsScore": score,
            "NewsCount": len(headlines),
            "Headlines": headlines
        }

    except (requests.RequestException, ET.ParseError):

        return {
            "NewsSentiment": "Unavailable",
            "NewsScore": None,
            "NewsCount": 0,
            "Headlines": []
        }
