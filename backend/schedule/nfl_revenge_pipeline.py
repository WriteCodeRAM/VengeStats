from db.queries.revenge_games import get_nfl_revenge_games
from db.venge_data import calculate_nfl_venge_score
from db.queries.nfl.teams import NFL_TEAM_ID_TO_ABBR
from nfl_api.utils.player_stats import get_all_nfl_player_data

def get_weekly_revenge_matchups(): 

    # NFL 2026 Week 14: Full slate (Thu Dec 10 - Mon Dec 14, ET)
    # Format: [away_team_id, home_team_id]  (IDs match ESPN/NFL Data Py)
    # Teams on bye: DAL, ARI
    matchups = [
        # Thursday Dec 10 (Thursday Night Football)
        ["16", "17"],  # MIN @ NE
        # Sunday Dec 13
        ["12",  "4"],  # KC  @ CIN
        ["1",   "5"],  # ATL @ CLE
        ["10",  "8"],  # TEN @ DET
        ["3",  "15"],  # CHI @ MIA
        ["7",  "20"],  # DEN @ NYJ
        ["11", "21"],  # IND @ PHI
        ["34", "28"],  # HOU @ WSH
        ["18", "29"],  # NO  @ CAR
        ["27", "33"],  # TB  @ BAL
        ["24", "13"],  # LAC @ LV
        ["14", "25"],  # LAR @ SF
        ["19", "26"],  # NYG @ SEA
        ["2",   "9"],  # BUF @ GB  (Sunday Night Football)
        # Monday Dec 14 (Monday Night Football)
        ["23", "30"],  # PIT @ JAX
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