from db import fetch_one, fetch_all

from app.services.match_service import overs_to_balls


def get_points_table(tournament_id):

    tournament = fetch_one(
        "SELECT * FROM tournaments WHERE id=%s",
        (tournament_id,)
    )

    if not tournament:
        return []

    teams = fetch_all(
        "SELECT * FROM teams WHERE tournament_id=%s",
        (tournament_id,)
    )

    matches = fetch_all(
        "SELECT * FROM matches WHERE tournament_id=%s",
        (tournament_id,)
    )

    table = {}

    for team in teams:

        table[team["id"]] = {
            "team": team["name"],
            "played": 0,
            "won": 0,
            "lost": 0,
            "tied": 0,
            "nr": 0,
            "points": 0,
            "runs_for": 0,
            "balls_for": 0,
            "runs_against": 0,
            "balls_against": 0,
            "nrr": 0.0
        }

    for match in matches:

        innings = fetch_all(
            """
            SELECT * FROM innings
            WHERE match_id=%s
            ORDER BY innings_number
            """,
            (match["id"],)
        )

        if len(innings) != 2:
            continue

        first, second = innings

        a = table[first["batting_team_id"]]
        b = table[second["batting_team_id"]]

        a["played"] += 1
        b["played"] += 1

        first_balls = overs_to_balls(first["overs"])
        second_balls = overs_to_balls(second["overs"])

        quota = tournament["overs"] * 6

        first_nrr_balls = (
            quota if first["wickets"] == 10
            else first_balls
        )

        second_nrr_balls = (
            quota if second["wickets"] == 10
            else second_balls
        )

        a["runs_for"] += first["runs"]
        a["balls_for"] += first_nrr_balls
        a["runs_against"] += second["runs"]
        a["balls_against"] += second_nrr_balls

        b["runs_for"] += second["runs"]
        b["balls_for"] += second_nrr_balls
        b["runs_against"] += first["runs"]
        b["balls_against"] += first_nrr_balls

        if match["winner_id"]:

            winner = table[match["winner_id"]]

            loser_id = (
                second["batting_team_id"]
                if match["winner_id"] == first["batting_team_id"]
                else first["batting_team_id"]
            )

            loser = table[loser_id]

            winner["won"] += 1
            winner["points"] += tournament["win_points"]

            loser["lost"] += 1

        elif match["result"] and "tie" in match["result"].lower():

            a["tied"] += 1
            b["tied"] += 1

            a["points"] += tournament["tie_points"]
            b["points"] += tournament["tie_points"]

        else:

            a["nr"] += 1
            b["nr"] += 1

            a["points"] += tournament["nr_points"]
            b["points"] += tournament["nr_points"]

    for row in table.values():

        scored = (
            row["runs_for"] * 6 / row["balls_for"]
            if row["balls_for"] else 0
        )

        conceded = (
            row["runs_against"] * 6 / row["balls_against"]
            if row["balls_against"] else 0
        )

        row["nrr"] = round(scored - conceded, 3)

    return sorted(
        table.values(),
        key=lambda x: (
            -x["points"],
            -x["nrr"],
            -x["won"]
        )
    )