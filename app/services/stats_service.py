
from db import fetch_all


def get_player_statistics(tournament_id):

    query = """
    SELECT
        p.id,
        p.name AS player,
        t.name AS team,

        -- Batting statistics
        COALESCE(b.runs, 0) AS runs,
        COALESCE(b.balls, 0) AS balls,
        COALESCE(b.fours, 0) AS fours,
        COALESCE(b.sixes, 0) AS sixes,
        COALESCE(b.outs, 0) AS outs,
        COALESCE(b.innings, 0) AS batting_innings,
        COALESCE(b.fifties, 0) AS fifties,

        -- Bowling statistics
        COALESCE(w.wickets, 0) AS wickets,
        COALESCE(w.three_fers, 0) AS three_fers,
        COALESCE(w.bowling_balls, 0) AS bowling_balls,
        COALESCE(w.runs_conceded, 0) AS runs_conceded,
        COALESCE(w.innings, 0) AS bowling_innings,
        COALESCE(w.dot_balls, 0) AS dot_balls

    FROM players p

    JOIN teams t
        ON t.id = p.team_id

    -- ======================================
    -- BATTING AGGREGATION
    -- ======================================

    LEFT JOIN (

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
                WHERE bp.runs >= 50
                AND bp.runs < 100
            )::INTEGER AS fifties

        FROM batting_performances bp

        JOIN innings i
            ON i.id = bp.innings_id

        JOIN matches m
            ON m.id = i.match_id

        WHERE m.tournament_id = %s

        GROUP BY bp.player_id

    ) b ON b.player_id = p.id

    -- ======================================
    -- BOWLING AGGREGATION
    -- ======================================

    LEFT JOIN (

        SELECT
            bw.player_id,

            SUM(bw.wickets)::INTEGER AS wickets,

            COUNT(*) FILTER (
                WHERE bw.wickets >= 3
            )::INTEGER AS three_fers,

            COUNT(*)::INTEGER AS innings,

            -- Convert cricket overs notation into legal balls.
            -- Example: 5.3 overs = 33 balls.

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

        JOIN innings i
            ON i.id = bw.innings_id

        JOIN matches m
            ON m.id = i.match_id

        WHERE m.tournament_id = %s

        GROUP BY bw.player_id

    ) w ON w.player_id = p.id

    WHERE t.tournament_id = %s

    ORDER BY runs DESC, wickets DESC

    """

    rows = fetch_all(
        query,
        (
            tournament_id,
            tournament_id,
            tournament_id
        )
    )

    # ======================================
    # CALCULATE DERIVED STATISTICS
    # ======================================

    for player in rows:

        # Batting average
        player["average"] = (
            round(
                player["runs"] / player["outs"],
                2
            )
            if player["outs"] else None
        )

        # Batting strike rate
        player["strike_rate"] = (
            round(
                player["runs"] * 100 / player["balls"],
                2
            )
            if player["balls"] else 0
        )

        # Total overs bowled in cricket notation
        player["bowling_overs"] = (
            f"{player['bowling_balls'] // 6}."
            f"{player['bowling_balls'] % 6}"
        )

        # Overall tournament economy
        player["economy"] = (
            round(
                player["runs_conceded"] * 6 /
                player["bowling_balls"],
                2
            )
            if player["bowling_balls"] else 0
        )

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

            JOIN players p
                ON p.id = bp.player_id

            JOIN teams t
                ON t.id = p.team_id

            JOIN innings i
                ON i.id = bp.innings_id

            JOIN matches m
                ON m.id = i.match_id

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

                COUNT(DISTINCT bw.innings_id)::INTEGER AS innings

            FROM bowling_performances bw

            JOIN players p
                ON p.id = bw.player_id

            JOIN teams t
                ON t.id = p.team_id

            JOIN innings i
                ON i.id = bw.innings_id

            JOIN matches m
                ON m.id = i.match_id

            WHERE m.tournament_id = %s

            GROUP BY p.id, p.name, t.name
        ),

        ranked AS (

            SELECT *,

                DENSE_RANK() OVER (
                    ORDER BY total_wickets DESC
                ) AS position

            FROM player_wickets
        )

        SELECT *
        FROM ranked
        WHERE position = 1
        ORDER BY player

    """

    orange_cap = fetch_all(
        orange_query,
        (tournament_id,)
    )

    purple_cap = fetch_all(
        purple_query,
        (tournament_id,)
    )

    # Do not award caps when there are no achievements.

    orange_cap = [
        p for p in orange_cap
        if p["total_runs"] > 0
    ]

    purple_cap = [
        p for p in purple_cap
        if p["total_wickets"] > 0
    ]

    return orange_cap, purple_cap
