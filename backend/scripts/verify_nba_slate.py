"""
Compare the games behind production /matchups with ESPN's slate for today (ET).
Exits 1 if they differ. Checking nba_slate_date alone is not enough: it can be right while the games are wrong.

Usage: cd backend && python -m scripts.verify_nba_slate
"""
import datetime
import sys
from zoneinfo import ZoneInfo

import requests

from db.queries.nba.teams import team_id_to_abbr
from schedule.get_schedule import get_nba_schedule

API = "https://vengestats-production.up.railway.app"


def fmt(games):
    return ", ".join(f"{team_id_to_abbr[a]} @ {team_id_to_abbr[h]}" for a, h in sorted(games)) or "no games"


def main():
    today = datetime.datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d")
    resp = requests.get(f"{API}/matchups", timeout=600)
    resp.raise_for_status()
    data = resp.json()

    live = {tuple(g) for g in data.get("nba_slate") or []}
    espn = {tuple(g) for g in get_nba_schedule(today.replace("-", ""))}
    print(f"site: {data.get('nba_slate_date')} | {fmt(live)}")
    print(f"ESPN: {today} | {fmt(espn)}")

    if data.get("nba_slate_date") != today or live != espn:
        sys.exit("Production is not serving today's NBA slate")


if __name__ == "__main__":
    main()
