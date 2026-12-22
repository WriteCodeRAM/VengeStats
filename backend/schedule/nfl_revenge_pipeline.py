from db.queries.revenge_games import get_nfl_revenge_games
from db.venge_data import calculate_nfl_venge_score
from db.queries.nfl.teams import NFL_TEAM_ID_TO_ABBR
from nfl_api.utils.player_stats import get_all_nfl_player_data

def get_weekly_revenge_matchups(): 

    # NFL 2026 Week 16: Full slate (Thu Dec 24 - Sun Dec 27, ET)
    # Format: [away_team_id, home_team_id]  (IDs match ESPN/NFL Data Py)
    # No teams on bye
    matchups = [
        # Thursday Dec 24 (Thursday Night Football)
        ["34", "21"],  # HOU @ PHI
        # Friday Dec 25 (Christmas)
        ["9",   "3"],  # GB  @ CHI
        ["2",   "7"],  # BUF @ DEN
        ["14", "26"],  # LAR @ SEA
        # Saturday Dec 26
        ["4",  "11"],  # CIN @ IND
        ["28", "16"],  # WSH @ MIN
        # Sunday Dec 27
        ["27",  "1"],  # TB  @ ATL
        ["24", "15"],  # LAC @ MIA
        ["22", "18"],  # ARI @ NO
        ["17", "20"],  # NE  @ NYJ
        ["29", "23"],  # CAR @ PIT
        ["5",  "33"],  # CLE @ BAL
        ["10", "13"],  # TEN @ LV
        ["25", "12"],  # SF  @ KC
        ["30",  "6"],  # JAX @ DAL  (Sunday Night Football)
        # Monday Dec 28 (Monday Night Football)
        ["19",  "8"],  # NYG @ DET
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