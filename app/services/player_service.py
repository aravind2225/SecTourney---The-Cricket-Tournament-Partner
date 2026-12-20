
import re


def normalize_team(name):
    """Normalize team names for reliable matching."""
    return re.sub(
        r"[^a-z0-9]",
        "",
        (name or "").casefold()
    )


def normalize_player_name(name):
    """
    Normalize player names.

    Danny (C)       -> danny
    Danny (WK)      -> danny
    Danny (C & WK)  -> danny
    """

    name = (name or "").replace("\xa0", " ").strip()

    name = re.sub(
        r"\s*\((?:c|wk|c\s*&\s*wk|rhb|lhb)\)\s*$",
        "",
        name,
        flags=re.IGNORECASE
    )

    name = re.sub(r"\s+", " ", name).strip()

    return re.sub(r"[^a-z0-9]", "", name.casefold())


def get_or_create_team(cur, tournament_id, team_name):
    """Find or create a team within a tournament."""

    team_name = (team_name or "").strip()
    normalized_name = normalize_team(team_name)

    if not normalized_name:
        raise ValueError("Team name cannot be empty.")

    cur.execute(
        """
        INSERT INTO teams (
            tournament_id,
            name,
            normalized_name
        )
        VALUES (%s, %s, %s)

        ON CONFLICT (tournament_id, normalized_name)
        DO UPDATE SET
            normalized_name = EXCLUDED.normalized_name

        RETURNING id, tournament_id, name, normalized_name
        """,
        (
            tournament_id,
            team_name,
            normalized_name
        )
    )

    return cur.fetchone()


def get_or_create_player(
    cur,
    team_id,
    player_name,
    captain=False,
    wicketkeeper=False
):
    """
    Find or create a player.

    IMPORTANT:
    A normalized player identity can belong to only
    one team in a tournament.

    The tournament_id is obtained from the team itself.
    """

    player_name = (player_name or "").strip()
    normalized_name = normalize_player_name(player_name)

    if not normalized_name:
        raise ValueError("Player name cannot be empty.")

    # Get tournament associated with this team.
    cur.execute(
        """
        SELECT id, tournament_id, name
        FROM teams
        WHERE id = %s
        """,
        (team_id,)
    )

    team = cur.fetchone()

    if not team:
        raise ValueError("Team does not exist.")

    tournament_id = team["tournament_id"]

    # --------------------------------------------------
    # 1. Search canonical player identity.
    # --------------------------------------------------

    cur.execute(
        """
        SELECT
            id,
            team_id,
            tournament_id,
            name,
            normalized_name

        FROM players

        WHERE tournament_id = %s
          AND normalized_name = %s

        FOR UPDATE
        """,
        (
            tournament_id,
            normalized_name
        )
    )

    player = cur.fetchone()

    # --------------------------------------------------
    # 2. Search registered aliases if canonical match
    #    was not found.
    # --------------------------------------------------

    if not player:

        cur.execute(
            """
            SELECT
                p.id,
                p.team_id,
                p.tournament_id,
                p.name,
                p.normalized_name

            FROM players p

            JOIN player_aliases pa
                ON pa.player_id = p.id

            WHERE p.tournament_id = %s
              AND pa.normalized_alias = %s

            FOR UPDATE OF p
            """,
            (
                tournament_id,
                normalized_name
            )
        )

        alias_matches = cur.fetchall()

        unique_matches = {
            row["id"]: row
            for row in alias_matches
        }

        if len(unique_matches) > 1:
            raise ValueError(
                f"Player alias '{player_name}' matches "
                "multiple player records. Resolve the "
                "existing aliases before uploading."
            )

        if unique_matches:
            player = next(iter(unique_matches.values()))

    # --------------------------------------------------
    # 3. Existing player found.
    # --------------------------------------------------

    if player:

        if player["team_id"] != team_id:

            cur.execute(
                """
                SELECT name
                FROM teams
                WHERE id = %s
                """,
                (player["team_id"],)
            )

            previous_team = cur.fetchone()

            previous_team_name = (
                previous_team["name"]
                if previous_team
                else "another team"
            )

            raise ValueError(
                f"PLAYER TEAM CONFLICT: '{player_name}' "
                f"already belongs to '{previous_team_name}'. "
                f"Cannot register the same player under "
                f"'{team['name']}' in this tournament."
            )

        # Update captain and wicketkeeper information.
        cur.execute(
            """
            UPDATE players

            SET
                is_captain = is_captain OR %s,
                is_wicketkeeper = is_wicketkeeper OR %s

            WHERE id = %s
            """,
            (
                bool(captain),
                bool(wicketkeeper),
                player["id"]
            )
        )

        return player

    # --------------------------------------------------
    # 4. Create a new player.
    # --------------------------------------------------

    cur.execute(
        """
        INSERT INTO players (
            tournament_id,
            team_id,
            name,
            normalized_name,
            is_captain,
            is_wicketkeeper
        )

        VALUES (%s, %s, %s, %s, %s, %s)

        RETURNING
            id,
            tournament_id,
            team_id,
            name,
            normalized_name
        """,
        (
            tournament_id,
            team_id,
            player_name,
            normalized_name,
            bool(captain),
            bool(wicketkeeper)
        )
    )

    return cur.fetchone()
