
from psycopg.types.json import Jsonb
import re

from db import get_connection

from app.services.player_service import (
    get_or_create_team,
    get_or_create_player,
    normalize_team
)


# ==================================================
# UTILITIES
# ==================================================

def overs_to_balls(overs):
    """Convert cricket overs notation into actual balls."""

    parts = str(overs).strip().split(".")

    whole = int(parts[0])
    balls = int(parts[1]) if len(parts) > 1 else 0

    if not 0 <= balls <= 5:
        raise ValueError("Invalid overs notation.")

    return whole * 6 + balls


def build_match_key(data):

    source_id = data.get("source_match_id")

    if source_id:
        return f"cricheroes:{source_id}"

    return "|".join([
        data.get("date", "").casefold().strip(),
        normalize_team(data["team1"]),
        normalize_team(data["team2"]),
        data.get("venue", "").casefold().strip()
    ])


def resolve_team(team_name, team1, team2):
    """Resolve a team name to one of the participating teams."""

    normalized = normalize_team(team_name)

    if normalized == team1["normalized_name"]:
        return team1

    if normalized == team2["normalized_name"]:
        return team2

    raise ValueError(
        f"Unknown team '{team_name}'. "
        f"Expected '{team1['name']}' or '{team2['name']}'."
    )


# ==================================================
# SAVE MATCH
# ==================================================

def save_match(
    tournament_id,
    data,
    pdf_filename=None
):

    if len(data.get("innings", [])) != 2:
        raise ValueError(
            "Exactly two innings are required."
        )

    if not data.get("squads"):
        raise ValueError(
            "No playing squads found in the PDF."
        )

    if not data.get("team1") or not data.get("team2"):
        raise ValueError(
            "Both participating team names are required."
        )

    # --------------------------------------------------
    # DATABASE TRANSACTION
    # --------------------------------------------------

    with get_connection() as conn:

        with conn.cursor() as cur:

            # ==========================================
            # STEP 1: REGISTER / RESOLVE TEAMS
            # ==========================================

            team1 = get_or_create_team(
                cur,
                tournament_id,
                data["team1"]
            )

            team2 = get_or_create_team(
                cur,
                tournament_id,
                data["team2"]
            )

            if team1["id"] == team2["id"]:
                raise ValueError(
                    "Both participating teams are identical."
                )

            # ==========================================
            # STEP 2: VALIDATE WINNER
            # ==========================================

            winner_id = None

            result_text = (
                data.get("result") or ""
            ).strip()

            winner_name = (
                data.get("winner") or ""
            ).strip()

            if not winner_name and result_text:

                match = re.match(
                    r"^\s*(.+?)\s+won\s+by\b",
                    result_text,
                    re.IGNORECASE
                )

                if match:
                    winner_name = match.group(1).strip()

            winner_normalized = normalize_team(winner_name)

            if winner_normalized:

                if winner_normalized == team1["normalized_name"]:
                    winner_id = team1["id"]

                elif winner_normalized == team2["normalized_name"]:
                    winner_id = team2["id"]

                else:
                    raise ValueError(
                        f"Winner mismatch. "
                        f"Extracted: '{winner_name}', "
                        f"Participating teams: "
                        f"'{team1['name']}' and "
                        f"'{team2['name']}'."
                    )

            # ==========================================
            # STEP 3: VALIDATE INNINGS TEAMS
            # ==========================================

            innings_team_ids = []

            for item in data["innings"]:

                batting_team = resolve_team(
                    item.get("team", ""),
                    team1,
                    team2
                )

                innings_team_ids.append(
                    batting_team["id"]
                )

            if set(innings_team_ids) != {
                team1["id"],
                team2["id"]
            }:

                raise ValueError(
                    "Each participating team must have "
                    "exactly one batting innings."
                )

            if innings_team_ids[0] == innings_team_ids[1]:

                raise ValueError(
                    "Both innings belong to the same team."
                )

            # ==========================================
            # STEP 4: REGISTER ALL SQUAD PLAYERS
            # ==========================================

            print("\n========== SQUAD REGISTRATION ==========")

            registered_players = {}

            for squad in data["squads"]:

                squad_team = resolve_team(
                    squad.get("team", ""),
                    team1,
                    team2
                )

                player_name = squad.get("player", "").strip()

                if not player_name:
                    continue

                player = get_or_create_player(
                    cur,
                    squad_team["id"],
                    player_name,
                    captain=squad.get("captain", False),
                    wicketkeeper=squad.get("wicketkeeper", False)
                )

                registered_players[player["id"]] = player

                print(
                    f"{player['name']} -> "
                    f"{squad_team['name']} "
                    f"(Player ID: {player['id']})"
                )

            print("========================================\n")

            # ==========================================
            # STEP 5: GENERATE MATCH KEY
            # ==========================================

            match_key = build_match_key(data)

            # ==========================================
            # STEP 6: INSERT MATCH
            # ==========================================

            cur.execute(
                """
                INSERT INTO matches (
                    tournament_id,
                    match_key,
                    team1_id,
                    team2_id,
                    winner_id,
                    match_date,
                    venue,
                    toss,
                    result,
                    player_of_match,
                    pdf_filename,
                    parsed_data
                )

                VALUES (
                    %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, %s
                )

                RETURNING id
                """,
                (
                    tournament_id,
                    match_key,
                    team1["id"],
                    team2["id"],
                    winner_id,
                    data.get("date"),
                    data.get("venue"),
                    data.get("toss"),
                    data.get("result"),
                    data.get("player_of_match"),
                    pdf_filename,
                    Jsonb(data)
                )
            )

            match_id = cur.fetchone()["id"]

            # ==========================================
            # STEP 7: SAVE INNINGS
            # ==========================================

            for number, item in enumerate(
                data["innings"],
                start=1
            ):

                batting_team = resolve_team(
                    item["team"],
                    team1,
                    team2
                )

                batting_team_id = batting_team["id"]

                bowling_team = (
                    team2
                    if batting_team_id == team1["id"]
                    else team1
                )

                bowling_team_id = bowling_team["id"]

                # --------------------------------------
                # INSERT INNINGS
                # --------------------------------------

                cur.execute(
                    """
                    INSERT INTO innings (
                        match_id,
                        innings_number,
                        batting_team_id,
                        runs,
                        wickets,
                        overs,
                        extras,
                        fall_of_wickets
                    )

                    VALUES (
                        %s, %s, %s, %s,
                        %s, %s, %s, %s
                    )

                    RETURNING id
                    """,
                    (
                        match_id,
                        number,
                        batting_team_id,
                        item.get("runs", 0),
                        item.get("wickets", 0),
                        item.get("overs", "0.0"),
                        Jsonb(item.get("extras", {})),
                        item.get("fall_of_wickets", "")
                    )
                )

                innings_id = cur.fetchone()["id"]

                # ==================================
                # STEP 8: BATTING PERFORMANCES
                # ==================================

                for bat in item.get("batting", []):

                    player = get_or_create_player(
                        cur,
                        batting_team_id,
                        bat["player"]
                    )

                    cur.execute(
                        """
                        INSERT INTO batting_performances (
                            innings_id,
                            player_id,
                            runs,
                            balls,
                            minutes,
                            fours,
                            sixes,
                            strike_rate,
                            dismissal,
                            is_not_out
                        )

                        VALUES (
                            %s, %s, %s, %s, %s,
                            %s, %s, %s, %s, %s
                        )
                        """,
                        (
                            innings_id,
                            player["id"],
                            bat.get("runs", 0),
                            bat.get("balls", 0),
                            bat.get("minutes", 0),
                            bat.get("fours", 0),
                            bat.get("sixes", 0),
                            bat.get("strike_rate", 0),
                            bat.get("dismissal", ""),
                            bat.get("not_out", False)
                        )
                    )

                # ==================================
                # STEP 9: BOWLING PERFORMANCES
                # ==================================

                for bowl in item.get("bowling", []):

                    player = get_or_create_player(
                        cur,
                        bowling_team_id,
                        bowl["player"]
                    )

                    # Validate cricket overs notation.
                    overs_to_balls(
                        bowl.get("overs", "0.0")
                    )

                    cur.execute(
                        """
                        INSERT INTO bowling_performances (
                            innings_id,
                            player_id,
                            overs,
                            maidens,
                            runs,
                            wickets,
                            dots,
                            fours,
                            sixes,
                            wides,
                            no_balls,
                            economy
                        )

                        VALUES (
                            %s, %s, %s, %s, %s, %s,
                            %s, %s, %s, %s, %s, %s
                        )
                        """,
                        (
                            innings_id,
                            player["id"],
                            bowl.get("overs", "0.0"),
                            bowl.get("maidens", 0),
                            bowl.get("runs", 0),
                            bowl.get("wickets", 0),
                            bowl.get("dots", 0),
                            bowl.get("fours", 0),
                            bowl.get("sixes", 0),
                            bowl.get("wides", 0),
                            bowl.get("no_balls", 0),
                            bowl.get("economy", 0)
                        )
                    )

            print(
                f"\nMatch {match_id} saved successfully."
            )

            return match_id
