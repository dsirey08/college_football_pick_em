"""The Odds API: fetching (network) and parsing (pure, testable offline)."""
import requests

BASE_URL = "https://api.the-odds-api.com/v4/sports/americanfootball_ncaaf/odds"


def fetch_spreads(api_key, bookmaker="betmgm"):
    """Call The Odds API once (1 credit) and return the parsed JSON list."""
    resp = requests.get(
        BASE_URL,
        params={"apiKey": api_key, "regions": "us", "markets": "spreads", "bookmakers": bookmaker},
        timeout=30,
    )
    if resp.status_code != 200:
        raise RuntimeError(f"Odds API returned {resp.status_code}: {resp.text[:200]}")
    print(f"Odds API credits remaining: {resp.headers.get('x-requests-remaining')}")
    return resp.json()


def parse_spreads(payload, bookmaker="betmgm"):
    """Turn an Odds API /odds response into one dict per game."""
    if not isinstance(payload, list):
        raise ValueError(f"Expected a list of games, got {type(payload).__name__}")
    rows = []
    for game in payload:
        book = next((b for b in game["bookmakers"] if b["key"] == bookmaker), None)
        home_spread = None
        if book is not None:
            market = next((m for m in book["markets"] if m["key"] == "spreads"), None)
            if market is not None:
                home = next((o for o in market["outcomes"] if o["name"] == game["home_team"]), None)
                if home is None:
                    raise ValueError(f"{game['home_team']!r} missing from outcomes in game {game['id']}")
                home_spread = home["point"]
        rows.append({
            "odds_event_id": game["id"],
            "commence_time": game["commence_time"],
            "home_team": game["home_team"],
            "away_team": game["away_team"],
            "home_spread": home_spread,
        })
    return rows
