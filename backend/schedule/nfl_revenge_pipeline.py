from db.queries.revenge_games import get_nfl_revenge_games
from db.venge_data import calculate_nfl_venge_score
from db.queries.nfl.teams import NFL_TEAM_ID_TO_ABBR
from nfl_api.utils.player_stats import get_all_nfl_player_data

def get_weekly_revenge_matchups(): 

    # NFL 2026 Week 13: Full slate (Thu Dec 3 - Mon Dec 7, ET)
    # Format: [away_team_id, home_team_id]  (IDs match ESPN/NFL Data Py)
    # Teams on bye: IND, LV, NYJ, BAL
    matchups = [
        # Thursday Dec 3 (Thursday Night Football)
        ["12", "14"],  # KC  @ LAR
        # Sunday Dec 6
        ["8",   "1"],  # DET @ ATL
        ["30",  "3"],  # JAX @ CHI
        ["4",   "5"],  # CIN @ CLE
        ["28", "10"],  # WSH @ TEN
        ["9",  "18"],  # GB  @ NO
        ["25", "19"],  # SF  @ NYG
        ["24", "27"],  # LAC @ TB
        ["15",  "7"],  # MIA @ DEN
        ["21", "22"],  # PHI @ ARI
        ["29", "16"],  # CAR @ MIN
        ["2",  "17"],  # BUF @ NE
        ["34", "23"],  # HOU @ PIT  (Sunday Night Football)
        # Monday Dec 7 (Monday Night Football)
        ["6",  "26"],  # DAL @ SEA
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