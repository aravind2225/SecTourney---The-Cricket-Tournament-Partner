
from db import fetch_all


def get_player_statistics(tournament_id):

    query = """
    WITH batting AS (
        SELECT
            bp.player_id,
            SUM(bp.runs)::INTEGER AS runs,
            SUM(bp.balls)::INTEGER AS balls,
            SUM(bp.fours)::INTEGER AS fours,
            SUM(bp.sixes)::INTEGER AS sixes,
            COUNT(*)::INTEGER AS innings,

            COUNT(*) FILTER (
                WHERE NOT bp.is_not_out
            )::INTEGER AS outs,

            COUNT(*) FILTER (
                WHERE bp.runs >= 50 AND bp.runs < 100
            )::INTEGER AS fifties

        FROM batting_performances bp
        JOIN innings i ON i.id = bp.innings_id
        JOIN matches m ON m.id = i.match_id
        WHERE m.tournament_id = %s
        GROUP BY bp.player_id
    ),

    bowling AS (
        SELECT
            bw.player_id,
            SUM(bw.wickets)::INTEGER AS wickets,

            COUNT(*) FILTER (
                WHERE bw.wickets >= 3
            )::INTEGER AS three_fers,

            COUNT(*)::INTEGER AS innings,

            SUM(
                SPLIT_PART(bw.overs, '.', 1)::INTEGER * 6
                +
                COALESCE(
                    NULLIF(
                        SPLIT_PART(bw.overs, '.', 2), ''
                    )::INTEGER,
                    0
                )
            )::INTEGER AS bowling_balls,

            SUM(bw.runs)::INTEGER AS runs_conceded,
            SUM(bw.dots)::INTEGER AS dot_balls

        FROM bowling_performances bw
        JOIN innings i ON i.id = bw.innings_id
        JOIN matches m ON m.id = i.match_id
        WHERE m.tournament_id = %s
        GROUP BY bw.player_id
    ),

    bowling_figures AS (
        SELECT
            bw.player_id,
            bw.wickets,
            bw.runs,
            bw.overs,

            ROW_NUMBER() OVER (
                PARTITION BY bw.player_id
                ORDER BY
                    bw.wickets DESC,
                    bw.runs ASC,
                    bw.overs ASC
            ) AS figure_rank

        FROM bowling_performances bw
        JOIN innings i ON i.id = bw.innings_id
        JOIN matches m ON m.id = i.match_id
        WHERE m.tournament_id = %s
          AND bw.wickets > 0
    )

    SELECT
        p.id,
        p.name AS player,
        t.name AS team,

        COALESCE(b.runs, 0) AS runs,
        COALESCE(b.balls, 0) AS balls,
        COALESCE(b.fours, 0) AS fours,
        COALESCE(b.sixes, 0) AS sixes,
        COALESCE(b.outs, 0) AS outs,
        COALESCE(b.innings, 0) AS batting_innings,
        COALESCE(b.fifties, 0) AS fifties,

        COALESCE(w.wickets, 0) AS wickets,
        COALESCE(w.three_fers, 0) AS three_fers,
        COALESCE(w.bowling_balls, 0) AS bowling_balls,
        COALESCE(w.runs_conceded, 0) AS runs_conceded,
        COALESCE(w.innings, 0) AS bowling_innings,
        COALESCE(w.dot_balls, 0) AS dot_balls,

        bf.wickets AS best_bowling_wickets,
        bf.runs AS best_bowling_runs,
        bf.overs AS best_bowling_overs

    FROM players p

    JOIN teams t
        ON t.id = p.team_id

    LEFT JOIN batting b
        ON b.player_id = p.id

    LEFT JOIN bowling w
        ON w.player_id = p.id

    LEFT JOIN bowling_figures bf
        ON bf.player_id = p.id
        AND bf.figure_rank = 1

    WHERE t.tournament_id = %s

    ORDER BY runs DESC, wickets DESC
    """

    rows = fetch_all(
        query,
        (
            tournament_id,
            tournament_id,
            tournament_id,
            tournament_id
        )
    )

    for player in rows:

        # Batting average
        player["average"] = (
            round(player["runs"] / player["outs"], 2)
            if player["outs"] > 0 else None
        )

        # Batting strike rate
        player["strike_rate"] = (
            round(player["runs"] * 100 / player["balls"], 2)
            if player["balls"] > 0 else 0
        )

        # Boundary count
        player["boundaries"] = (
            player["fours"] + player["sixes"]
        )

        # Balls per boundary
        player["balls_per_boundary"] = (
            round(
                player["balls"] / player["boundaries"],
                2
            )
            if player["boundaries"] > 0 else None
        )

        # Bowling overs in cricket notation
        player["bowling_overs"] = (
            f"{player['bowling_balls'] // 6}."
            f"{player['bowling_balls'] % 6}"
        )

        # Bowling economy
        player["economy"] = (
            round(
                player["runs_conceded"] * 6 /
                player["bowling_balls"],
                2
            )
            if player["bowling_balls"] > 0 else 0
        )

        # Bowling average
        player["bowling_average"] = (
            round(
                player["runs_conceded"] / player["wickets"],
                2
            )
            if player["wickets"] > 0 else None
        )

        # Bowling strike rate
        player["bowling_strike_rate"] = (
            round(
                player["bowling_balls"] / player["wickets"],
                2
            )
            if player["wickets"] > 0 else None
        )

        # Best individual bowling figures
        if player["best_bowling_wickets"] is not None:
            player["best_bowling_figures"] = (
                f"{player['best_bowling_wickets']}/"
                f"{player['best_bowling_runs']}"
            )
        else:
            player["best_bowling_figures"] = "—"

    return rows


# ==========================================
# ORANGE CAP AND PURPLE CAP
# ==========================================

def get_cap_leaders(tournament_id):

    orange_query = """
        WITH player_runs AS (
            SELECT
                p.id,
                p.name AS player,
                t.name AS team,
                SUM(bp.runs)::INTEGER AS total_runs,
                COUNT(DISTINCT bp.innings_id)::INTEGER AS innings

            FROM batting_performances bp
            JOIN players p ON p.id = bp.player_id
            JOIN teams t ON t.id = p.team_id
            JOIN innings i ON i.id = bp.innings_id
            JOIN matches m ON m.id = i.match_id

            WHERE m.tournament_id = %s

            GROUP BY p.id, p.name, t.name
        ),

        ranked AS (
            SELECT *,
                DENSE_RANK() OVER (
                    ORDER BY total_runs DESC
                ) AS position
            FROM player_runs
        )

        SELECT *
        FROM ranked
        WHERE position = 1
        ORDER BY player
    """

    purple_query = """
        WITH player_wickets AS (
            SELECT
                p.id,
                p.name AS player,
                t.name AS team,
                SUM(bw.wickets)::INTEGER AS total_wickets,
                ROUND(
                    SUM(bw.runs) * 6.0 / NULLIF(
                        SUM(
                            FLOOR(bw.overs::NUMERIC) * 6 + 
                            ROUND((bw.overs::NUMERIC - FLOOR(bw.overs::NUMERIC)) * 10)
                        ),
                        0
                    ),
                    2
                ) AS economy,
                COUNT(DISTINCT bw.innings_id)::INTEGER AS innings

            FROM bowling_performances bw
            JOIN players p ON p.id = bw.player_id
            JOIN teams t ON t.id = p.team_id
            JOIN innings i ON i.id = bw.innings_id
            JOIN matches m ON m.id = i.match_id

            WHERE m.tournament_id = %s AND NULLIF(TRIM(bw.overs), '')::NUMERIC > 0

            GROUP BY p.id, p.name, t.name
        ),

        ranked AS (
            SELECT *,
                DENSE_RANK() OVER (
                    ORDER BY total_wickets DESC, economy ASC NULLS LAST
                ) AS position
            FROM player_wickets
        )

        SELECT *
        FROM ranked
        WHERE position = 1
        ORDER BY player
    """

    orange_cap = fetch_all(orange_query, (tournament_id,))
    purple_cap = fetch_all(purple_query, (tournament_id,))

    orange_cap = [
        p for p in orange_cap
        if p["total_runs"] > 0
    ]

    purple_cap = [
        p for p in purple_cap
        if p["total_wickets"] > 0
    ]

    return orange_cap, purple_cap


# ==========================================
# MATCH STATISTICS / TOURNAMENT RECORDS
# ==========================================

def get_match_statistics(tournament_id):

    rows = fetch_all(
        """
        SELECT
            m.id AS match_id,
            m.match_date,
            m.venue,
            m.result,
            m.winner_id,
            i.innings_number,
            i.batting_team_id,
            t.name AS batting_team,
            i.runs,
            i.wickets,
            i.overs

        FROM matches m

        JOIN innings i
            ON i.match_id = m.id

        JOIN teams t
            ON t.id = i.batting_team_id

        WHERE m.tournament_id = %s

        ORDER BY m.id, i.innings_number
        """,
        (tournament_id,)
    )

    matches = {}

    for row in rows:

        match_id = row["match_id"]

        if match_id not in matches:
            matches[match_id] = {
                "match_id": match_id,
                "match_date": row["match_date"],
                "venue": row["venue"],
                "result": row["result"],
                "winner_id": row["winner_id"],
                "innings": []
            }

        matches[match_id]["innings"].append({
            "team_id": row["batting_team_id"],
            "team": row["batting_team"],
            "runs": int(row["runs"] or 0),
            "wickets": int(row["wickets"] or 0),
            "overs": row["overs"] or "0.0"
        })

    team_totals = []
    successful_chases = []
    victories_by_runs = []
    match_aggregates = []
    totals_150_by_team = {}

    for match in matches.values():

        innings = match["innings"]

        if len(innings) != 2:
            continue

        first, second = innings

        common = {
            "match_id": match["match_id"],
            "match_date": match["match_date"],
            "venue": match["venue"],
            "result": match["result"]
        }

        for current, opponent in (
            (first, second),
            (second, first)
        ):

            team_totals.append({
                **common,
                "team": current["team"],
                "runs": current["runs"],
                "wickets": current["wickets"],
                "overs": current["overs"],
                "opponent": opponent["team"]
            })

        for item in (first, second):

            if item["runs"] >= 150:

                name = item["team"]

                if name not in totals_150_by_team:
                    totals_150_by_team[name] = {
                        "team": name,
                        "total_150_plus": 0,
                        "highest_total": 0
                    }

                totals_150_by_team[name]["total_150_plus"] += 1

                totals_150_by_team[name]["highest_total"] = max(
                    totals_150_by_team[name]["highest_total"],
                    item["runs"]
                )

        match_aggregates.append({
            **common,
            "team1": first["team"],
            "team1_runs": first["runs"],
            "team1_wickets": first["wickets"],
            "team2": second["team"],
            "team2_runs": second["runs"],
            "team2_wickets": second["wickets"],
            "aggregate": first["runs"] + second["runs"]
        })

        if (
            match["winner_id"] == second["team_id"]
            and second["runs"] > first["runs"]
        ):

            successful_chases.append({
                **common,
                "team": second["team"],
                "opponent": first["team"],
                "target": first["runs"] + 1,
                "runs": second["runs"],
                "wickets": second["wickets"],
                "overs": second["overs"]
            })

        if (
            match["winner_id"] == first["team_id"]
            and first["runs"] > second["runs"]
        ):

            victories_by_runs.append({
                **common,
                "winner": first["team"],
                "opponent": second["team"],
                "margin": first["runs"] - second["runs"],
                "winner_runs": first["runs"],
                "opponent_runs": second["runs"]
            })

    def leaders(records, value_key, reverse=True):

        if not records:
            return []

        best_value = (
            max if reverse else min
        )(
            record[value_key] for record in records
        )

        return sorted(
            [
                r for r in records
                if r[value_key] == best_value
            ],
            key=lambda r: (
                str(
                    r.get("team")
                    or r.get("winner")
                    or ""
                ).lower(),
                r["match_id"]
            )
        )

    most_150_totals = sorted(
        totals_150_by_team.values(),
        key=lambda item: (
            -item["total_150_plus"],
            -item["highest_total"],
            item["team"].lower()
        )
    )

    return {
        "highest_team_total": leaders(team_totals, "runs"),
        "lowest_team_total": leaders(
            team_totals, "runs", reverse=False
        ),
        "highest_successful_chase": leaders(
            successful_chases, "target"
        ),
        "biggest_victory_by_runs": leaders(
            victories_by_runs, "margin"
        ),
        "highest_scoring_match": leaders(
            match_aggregates, "aggregate"
        ),
        "most_150_plus_totals": most_150_totals
    }
