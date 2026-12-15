from db.queries.revenge_games import get_nfl_revenge_games
from db.venge_data import calculate_nfl_venge_score
from db.queries.nfl.teams import NFL_TEAM_ID_TO_ABBR
from nfl_api.utils.player_stats import get_all_nfl_player_data

def get_weekly_revenge_matchups(): 

    # NFL 2026 Week 15: Full slate (Thu Dec 17 - Mon Dec 21, ET)
    # Format: [away_team_id, home_team_id]  (IDs match ESPN/NFL Data Py)
    # No teams on bye
    matchups = [
        # Thursday Dec 17 (Thursday Night Football)
        ["25", "24"],  # SF  @ LAC
        # Saturday Dec 19
        ["26", "21"],  # SEA @ PHI
        ["3",   "2"],  # CHI @ BUF
        # Sunday Dec 20
        ["15",  "9"],  # MIA @ GB
        ["11", "10"],  # IND @ TEN
        ["5",  "19"],  # CLE @ NYG
        ["33", "23"],  # BAL @ PIT
        ["18", "27"],  # NO  @ TB
        ["1",  "28"],  # ATL @ WSH
        ["4",  "29"],  # CIN @ CAR
        ["30", "34"],  # JAX @ HOU
        ["20", "22"],  # NYJ @ ARI
        ["7",  "13"],  # DEN @ LV
        ["6",  "14"],  # DAL @ LAR
        ["8",  "16"],  # DET @ MIN  (Sunday Night Football)
        # Monday Dec 21 (Monday Night Football)
        ["17", "12"],  # NE  @ KC
    ]

    revenge_players = get_nfl_revenge_games(matchups)
    
    for player in revenge_players:
        nfl_id = player["nfl_data_id"]
        opp_abbr = NFL_TEAM_ID_TO_ABBR[int(player["opponent_team_id"])]

        # Use departure_year if available; fall back to season_start so we don't
        # default to the current year (which has no data yet)
        departure = player["departure_year"] or player["season_start"] or 2020

        revenge_games_df, non_revenge_games_df, wins, losses, total_revenge_games = get_all_nfl_player_data(
            nfl_id, opp_abbr, departure
        )
            
        player["record"] = f"{wins}-{losses}"
        player["total_revenge_games"] = total_revenge_games
        
        # Calculate venge score with the data we already have
        venge_score, differentials = calculate_nfl_venge_score(
            player, revenge_games_df, non_revenge_games_df
        )
        
        player["revenge_score"] = venge_score
        player["differentials"] = differentials

    return revenge_players