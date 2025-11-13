from flask import Flask, render_template_string
import requests
import html
from bs4 import BeautifulSoup
import time

app = Flask(__name__)

COINGECKO_BASE = "https://api.coingecko.com/api/v3"
VS_CURRENCY = "usd"
TOP_N = 20  # number of top coins to show

DEMO_DESCRIPTIONS = {
    "usdc": "USD Coin (USDC) — a stablecoin pegged 1:1 to the US dollar for fast and secure digital transactions.",
    "bnb": "BNB — Binance Smart Chain’s native token used for fees, staking, and ecosystem governance.",
    "steth": "Lido Staked Ether (stETH) — liquid staking derivative of ETH that earns staking rewards.",
    "btc": "Bitcoin (BTC) — the first decentralized cryptocurrency used as digital gold.",
    "eth": "Ethereum (ETH) — native cryptocurrency powering smart contracts and decentralized apps."
}


def clean_description(raw_html):
    """Clean HTML description text."""
    if not raw_html:
        return ""
    soup = BeautifulSoup(raw_html, "html.parser")
    text = soup.get_text(separator=" ", strip=True)
    return html.unescape(" ".join(text.split()))


def get_demo_description(symbol, name=None):
    """Return a demo description if the real one is missing."""
    symbol = symbol.lower()
    if symbol in DEMO_DESCRIPTIONS:
        return DEMO_DESCRIPTIONS[symbol]
    return f"{name or symbol.upper()} — demo description: a cryptocurrency used for digital transactions and blockchain applications."


def fetch_crypto_data():
    """Fetch crypto data from CoinGecko API."""
    url = f"{COINGECKO_BASE}/coins/markets"
    params = {
        "vs_currency": VS_CURRENCY,
        "order": "market_cap_desc",
        "per_page": TOP_N,
        "page": 1,
        "price_change_percentage": "24h"
    }
    response = requests.get(url, params=params, timeout=15)
    response.raise_for_status()
    coins = response.json()

    data = []
    for coin in coins:
        coin_id = coin.get("id")
        symbol = coin.get("symbol")
        name = coin.get("name")
        price = coin.get("current_price")
        change_24h = coin.get("price_change_percentage_24h")

        # fetch coin details for description
        desc = ""
        try:
            details = requests.get(
                f"{COINGECKO_BASE}/coins/{coin_id}",
                params={
                    "localization": "false",
                    "tickers": "false",
                    "market_data": "false",
                    "community_data": "false",
                    "developer_data": "false",
                    "sparkline": "false"
                },
                timeout=15
            )
            details.raise_for_status()
            desc_html = details.json().get("description", {}).get("en", "")
            desc = clean_description(desc_html)
            if not desc:
                desc = get_demo_description(symbol, name)
        except Exception:
            desc = get_demo_description(symbol, name)

        data.append({
            "name": name,
            "symbol": symbol.upper(),
            "price": price,
            "change": change_24h,
            "description": desc
        })
        time.sleep(1)  # avoid rate limit

    return data


# HTML Template for displaying
TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>Cryptocurrency Price Tracker</title>
  <style>
    body { font-family: Arial, sans-serif; background-color: #f5f5f5; margin: 0; padding: 20px; }
    h1 { text-align: center; color: #333; }
    table { width: 100%; border-collapse: collapse; margin-top: 20px; background-color: white; }
    th, td { padding: 10px; text-align: left; border-bottom: 1px solid #ddd; }
    th { background-color: #4CAF50; color: white; }
    tr:hover { background-color: #f1f1f1; }
    .price { font-weight: bold; color: #2c3e50; }
    .pos { color: green; }
    .neg { color: red; }
    .desc { font-size: 0.9em; color: #555; }
  </style>
</head>
<body>
  <h1>💰 Cryptocurrency Price Tracker</h1>
  <table>
    <tr>
      <th>#</th>
      <th>Name</th>
      <th>Symbol</th>
      <th>Price (USD)</th>
      <th>24h Change (%)</th>
      <th>Description</th>
    </tr>
    {% for c in data %}
    <tr>
      <td>{{ loop.index }}</td>
      <td>{{ c.name }}</td>
      <td>{{ c.symbol }}</td>
      <td class="price">${{ "%.2f"|format(c.price) }}</td>
      <td class="{{ 'pos' if c.change and c.change>0 else 'neg' }}">{{ "%.2f"|format(c.change or 0) }}</td>
      <td class="desc">{{ c.description }}</td>
    </tr>
    {% endfor %}
  </table>
</body>
</html>
"""


@app.route("/")
def home():
    data = fetch_crypto_data()
    return render_template_string(TEMPLATE, data=data)


if __name__ == "__main__":
    print("Running on http://127.0.0.1:5000 ...")
    app.run(debug=True)
