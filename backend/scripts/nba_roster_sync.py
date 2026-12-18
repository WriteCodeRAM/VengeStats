"""Sync every NBA roster in the DB with ESPN. Dry run by default; pass --apply to write.

Fetches all 30 ESPN rosters first and aborts if any fetch fails, so a partial roster can never
send real players to free agency. All writes happen in one transaction.

For each change:
  MOVED         current_team_id -> ESPN team, prev_team_id -> team they left, old stint closed,
                new current stint (first_game_date today, games_played 0)
  OFF ROSTER    on no ESPN roster: moved to free agency (team 31), current stint closed
  NEW           not in the DB: inserted with a current stint
Departure methods are left NULL and listed for research (see CLAUDE.md, Departure Methods).
Duplicate DB rows are reported, never changed.

Usage (from backend/):  python -m scripts.nba_roster_sync [--apply]
"""
import datetime
import sys
from collections import defaultdict
from zoneinfo import ZoneInfo

from db.database import get_connection
from db.queries.nba.teams import team_id_to_abbr
from nba_utils.utils.espn_client import fetch_espn_json
from nba_utils.utils.player_utils import ESPN_ROSTER_URL, TEAM_ID_TO_ESPN_ID, _norm

FREE_AGENCY = 31


def abbr(team_id):
    return team_id_to_abbr.get(team_id, "FA" if team_id == FREE_AGENCY else f"#{team_id}")


def fetch_espn_rosters():
    """{normalized full name: (team_id, full name)} for every player on an ESPN roster."""
    rosters = {}
    for team_id, espn_id in TEAM_ID_TO_ESPN_ID.items():
        athletes = fetch_espn_json(ESPN_ROSTER_URL.format(espn_id), timeout=15).get("athletes", [])
        if not athletes:
            raise RuntimeError(f"ESPN returned an empty roster for {abbr(team_id)}")
        for a in athletes:
            rosters[_norm(a["fullName"])] = (team_id, a["fullName"])
    return rosters


def plan_changes(cur, espn):
    cur.execute("SELECT id, first_name, last_name, current_team_id FROM nba_players")
    by_name = defaultdict(list)
    for pid, first, last, team in cur.fetchall():
        by_name[_norm(f"{first} {last}")].append((pid, f"{first} {last}", team))

    moved, new, duplicates = [], [], []
    for key, (team, name) in espn.items():
        rows = by_name.get(key, [])
        if len(rows) > 1:
            duplicates.append((name, rows, team))
        elif not rows:
            new.append((name, team))
        elif rows[0][2] != team:
            moved.append((rows[0][0], rows[0][1], rows[0][2], team))

    off_roster = [
        rows[0] for key, rows in by_name.items()
        if len(rows) == 1 and key not in espn and rows[0][2] not in (None, FREE_AGENCY)
    ]
    return moved, off_roster, new, duplicates


def close_current_stints(cur, player_id):
    cur.execute("UPDATE nba_player_team_stints_api SET is_current = FALSE WHERE player_id = %s AND is_current", (player_id,))


def add_current_stint(cur, player_id, team_id, today):
    cur.execute(
        """INSERT INTO nba_player_team_stints_api (player_id, team_id, first_game_date, games_played, is_current)
           VALUES (%s, %s, %s, 0, TRUE)
           ON CONFLICT (player_id, team_id, first_game_date) DO UPDATE SET is_current = TRUE""",
        (player_id, team_id, today),
    )


def apply_changes(cur, moved, off_roster, new, today):
    for pid, _, old_team, new_team in moved:
        cur.execute(
            """UPDATE nba_players
               SET current_team_id = %s,
                   prev_team_id = CASE WHEN COALESCE(%s, %s) = %s THEN prev_team_id ELSE %s END
               WHERE id = %s""",
            (new_team, old_team, FREE_AGENCY, FREE_AGENCY, old_team, pid),
        )
        close_current_stints(cur, pid)
        add_current_stint(cur, pid, new_team, today)

    for pid, _, old_team in off_roster:
        cur.execute("UPDATE nba_players SET current_team_id = %s, prev_team_id = %s WHERE id = %s",
                    (FREE_AGENCY, old_team, pid))
        close_current_stints(cur, pid)

    for name, team in new:
        first, _, last = name.partition(" ")
        cur.execute("INSERT INTO nba_players (first_name, last_name, current_team_id) VALUES (%s, %s, %s) RETURNING id",
                    (first, last, team))
        add_current_stint(cur, cur.fetchone()[0], team, today)


def main():
    apply = "--apply" in sys.argv
    today = datetime.datetime.now(ZoneInfo("America/New_York")).date()
    espn = fetch_espn_rosters()
    print(f"ESPN: {len(espn)} players on 30 rosters")

    with get_connection() as conn, conn.cursor() as cur:
        moved, off_roster, new, duplicates = plan_changes(cur, espn)

        print(f"\nMOVED ({len(moved)}): departure method for the team they left needs research")
        for pid, name, old, team in sorted(moved, key=lambda m: m[1]):
            print(f"  {name} (id {pid}): {abbr(old)} -> {abbr(team)}")
        print(f"\nOFF ROSTER -> FA ({len(off_roster)}): waived, released, unsigned or retired")
        for pid, name, old in sorted(off_roster, key=lambda m: m[1]):
            print(f"  {name} (id {pid}): {abbr(old)} -> FA")
        print(f"\nNEW ({len(new)}): no career stints yet")
        for name, team in sorted(new):
            print(f"  {name}: {abbr(team)}")
        print(f"\nDUPLICATE DB ROWS ({len(duplicates)}): not changed, fix by hand")
        for name, rows, team in duplicates:
            print(f"  {name} (ESPN {abbr(team)}): " + ", ".join(f"id {r[0]} on {abbr(r[2])}" for r in rows))

        if not apply:
            print("\nDry run: nothing written. Re-run with --apply to write these changes.")
            return
        apply_changes(cur, moved, off_roster, new, today)
        conn.commit()
        print(f"\nApplied: {len(moved)} moved, {len(off_roster)} to FA, {len(new)} added.")


if __name__ == "__main__":
    main()
