import time
from datetime import datetime

import pandas as pd

# nfl_data_py's schedule and weekly stats sources are retired, so read nflverse's files directly
NFLVERSE_URL = "https://github.com/nflverse/nflverse-data/releases/download"
CACHE_SECONDS = 6 * 60 * 60

# nflverse team codes -> ours, including relocated franchises
TEAM_ABBR_FIXES = {'LA': 'LAR', 'STL': 'LAR', 'SD': 'LAC', 'OAK': 'LV'}

WEEKLY_COLUMNS = [
    'player_id', 'player_name', 'team', 'opponent_team',
    'week', 'season', 'position', 'fantasy_points', 'fantasy_points_ppr',
    'receiving_yards', 'receiving_tds', 'receptions', 'targets',
    'rushing_yards', 'rushing_tds', 'carries',
    'passing_yards', 'passing_tds', 'completions', 'attempts', 'passing_interceptions'
]
SCHEDULE_COLUMNS = ['season', 'week', 'home_team', 'away_team', 'home_score', 'away_score']

_cache = {}


def current_nfl_season() -> int:
    """Season start year: 2026 = the 2026-27 season."""
    now = datetime.now()
    return now.year if now.month >= 9 else now.year - 1


def _load(path: str, columns: list, team_columns: list) -> pd.DataFrame:
    cached = _cache.get(path)
    if cached and time.time() - cached[0] < CACHE_SECONDS:
        return cached[1]
    try:
        df = pd.read_parquet(f"{NFLVERSE_URL}/{path}", columns=columns)
    except Exception as e:
        if cached:
            print(f"nflverse refresh failed for {path}, using older copy: {e}")
            return cached[1]
        raise
    df[team_columns] = df[team_columns].replace(TEAM_ABBR_FIXES)
    _cache[path] = (time.time(), df)
    return df


def load_weekly_stats(season: int) -> pd.DataFrame:
    """Per-game player stats for one season, regular season and playoffs."""
    df = _load(f"stats_player/stats_player_week_{season}.parquet", WEEKLY_COLUMNS, ['team', 'opponent_team'])
    return df.rename(columns={'team': 'recent_team', 'passing_interceptions': 'interceptions'})


def load_schedules() -> pd.DataFrame:
    """Every NFL game since 1999, with final scores once played."""
    return _load("schedules/games.parquet", SCHEDULE_COLUMNS, ['home_team', 'away_team'])
