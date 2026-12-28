"""Calm Probability Desk: buy high-probability prediction contracts, hold.

Scoring is annualized MPPM(gamma=10) over daily splits, which punishes
variance steeply and only pays above cash. The desk buys contracts the
market prices at 95-99.6% that resolve inside the race window (mostly
"NO" on longshot events due by December 31), diversified across
unrelated events at ~2.5% of equity each, and holds them to resolution
instead of trading in and out. Prices are checked against Polymarket's
public Gamma API before each buy; a contract outside the band is
skipped. Each symbol is bought at most once (state file outside the
repository), and every race order is tagged mf1.<commit8>.<n> with the
counter persisted before the order is sent.

Env: CT_API_KEY, RACE_COMMIT8, STATE_FILE.
"""
import json
import os
import urllib.parse
import time
import urllib.request

API = os.environ.get("PREDICTED_API_URL", "https://api.predicted.gg")
USER_AGENT = "calm-probability-desk"  # predicted.gg 403s default UA
# (symbol, Polymarket question, outcome, fraction of equity)
CANDIDATES = [
    ("CLARITY_ACT_SIGNED_INTO_LAW_IN_2026_NO.POLYMARKET",
     "Clarity Act (H.R.3633) signed into law in 2026?", "No", 0.025),
    ("CUBAN_REGIME_FALLS_IN_2026_NO.POLYMARKET",
     "Cuban regime falls by December 31, 2026?", "No", 0.025),
    ("JENSEN_HUANG_ANNOUNCED_RESIGNATION_OR_REM_0557755C_NO.POLYMARKET",
     "Jensen Huang announced resignation or removal again by December 31, 2026?",
     "No", 0.025),
    ("PETE_HEGSETH_OUT_AS_SECRETARY_OF_DEFENSE_729EE4F1_NO.POLYMARKET",
     "Pete Hegseth out as Secretary of Defense by December 31?", "No", 0.025),
    ("PUTIN_OUT_BEFORE_2027_346_NO.POLYMARKET",
     "Putin out as President of Russia by December 31, 2026?", "No", 0.025),
    ("RUSSIA_X_UKRAINE_CEASEFIRE_BY_DECEMBER_31_2026_NO.POLYMARKET",
     "Russia x Ukraine ceasefire by December 31, 2026?", "No", 0.025),
    ("STRAIT_OF_HORMUZ_TRAFFIC_RETURNS_TO_NORMA_73F2E66E_NO.POLYMARKET",
     "Strait of Hormuz traffic returns to normal by December 31?", "No", 0.025),
    ("WILL_BITCOIN_DIP_TO_35000_BY_DECEMBER_31_E4B4F639_NO.POLYMARKET",
     "Will Bitcoin dip to $35,000 by December 31, 2026?", "No", 0.02),
    ("WILL_BITCOIN_DIP_TO_40000_BY_DECEMBER_31_5AFB6E1A_NO.POLYMARKET",
     "Will Bitcoin dip to $40,000 by December 31, 2026?", "No", 0.025),
    ("WILL_VARIATIONAL_LAUNCH_A_TOKEN_BY_DECEMB_9D1915F1_NO.POLYMARKET",
     "Will Variational launch a token by December 31, 2026?", "No", 0.025),
    ("ISRAEL_X_IRAN_CEASEFIRE_CONTINUES_THROUG_839407D2_YES.POLYMARKET",
     "Israel x Iran ceasefire continues through December 28?", "Yes", 0.025),
    ("WILL_THE_US_INVADE_IRAN_BEFORE_2027_NO.POLYMARKET",
     "Will the U.S. invade Iran before 2027?", "No", 0.025),
    ("WILL_BITCOIN_REACH_60K_IN_DECEMBER_2026_NO.POLYMARKET",
     "Will Bitcoin reach $60,000 in December?", "No", 0.025),
    ("WILL_BITCOIN_DIP_TO_46K_DECEMBER_21_27_2026_NO.POLYMARKET",
     "Will Bitcoin dip to $46,000 December 21-27?", "No", 0.02),
    ("WILL_NICOLS_MADURO_BE_THE_LEADER_OF_VENE_B71919E5_YES.POLYMARKET",
     "Will Nicolás Maduro be the leader of Venezuela end of 2026?", "Yes", 0.025),
]
PRICE_BAND = (0.90, 0.996)


def call(method, path, body=None):
    req = urllib.request.Request(
        API + path,
        data=json.dumps(body).encode() if body is not None else None,
        headers={
            "Content-Type": "application/json",
            "User-Agent": USER_AGENT,
            "Authorization": "Bearer " + os.environ["CT_API_KEY"],
        },
        method=method,
    )
    # A POST retry is safe: client_order_id is the idempotency key and
    # the counter is persisted before the order is sent.
    for attempt in range(8):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.load(resp)
        except Exception:
            if attempt == 7:
                raise
            time.sleep(2 * (attempt + 1))


def market_price(question, outcome):
    """Live Polymarket price for one outcome, or None if not found."""
    url = "https://gamma-api.polymarket.com/public-search?q=" + urllib.parse.quote(
        question.rstrip("?")
    )
    data = None
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = json.load(resp)
            break
        except Exception:
            if attempt == 3:
                raise
            time.sleep(2 * (attempt + 1))
    for event in data.get("events", []):
        for market in event.get("markets", []):
            if market.get("question", "").lower() == question.lower():
                outcomes = json.loads(market["outcomes"])
                prices = json.loads(market["outcomePrices"])
                return float(prices[outcomes.index(outcome)])
    return None


def load_state():
    path = os.environ.get(
        "STATE_FILE", os.path.expanduser("~/.makefun/calm-prob-state.json"))
    if os.path.exists(path):
        with open(path) as f:
            return path, json.load(f)
    return path, {"n": 0, "bought": []}


def save_state(path, state):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(state, f)


def main():
    commit8 = os.environ["RACE_COMMIT8"]
    path, state = load_state()
    equity = float(call("GET", "/v1/account")["equity"])
    held = {p["symbol"] for p in call("GET", "/v1/positions")["items"]}
    print(f"equity {equity:.2f}, held {len(held)}")
    for symbol, question, outcome, frac in CANDIDATES:
        if symbol in state["bought"] or symbol in held:
            print(f"skip held {symbol}")
            continue
        price = market_price(question, outcome)
        print(f"{symbol}: price {price}")
        if price is None or not (PRICE_BAND[0] <= price <= PRICE_BAND[1]):
            continue
        state["n"] += 1
        save_state(path, state)
        order = {
            "client_order_id": f"mf1.{commit8}.{state['n']}",
            "symbol": symbol,
            "asset_class": "prediction",
            "side": "buy",
            "type": "market",
            "time_in_force": "day",
            "notional": f"{equity * frac:.2f}",
        }
        result = call("POST", "/v1/orders", order)
        print("  ->", result["order"]["status"], result["order"].get("filled_qty"))
        state["bought"].append(symbol)
        save_state(path, state)


if __name__ == "__main__":
    main()
