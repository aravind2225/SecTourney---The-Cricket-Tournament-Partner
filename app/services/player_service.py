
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

    return re.sub(
        r"[^a-z0-9]",
        "",
        name.casefold()
    )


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
    Find or create a player within a specific team.

    Player identity is scoped to team_id.

    Therefore:
        Veerendra + BROCODE_XI
        Veerendra + NCF GYM GIANTS

    are treated as separate player records.

    A player record itself can belong to only one team
    because players.team_id is a single foreign key.
    """

    player_name = (player_name or "").strip()
    normalized_name = normalize_player_name(player_name)

    if not normalized_name:
        raise ValueError("Player name cannot be empty.")

    # --------------------------------------------------
    # 1. Validate team and obtain tournament.
    # --------------------------------------------------

    cur.execute(
        """
        SELECT
            id,
            tournament_id,
            name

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
    # 2. Search canonical player name within this team.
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

        WHERE team_id = %s
          AND normalized_name = %s

        FOR UPDATE
        """,
        (
            team_id,
            normalized_name
        )
    )

    player = cur.fetchone()

    # --------------------------------------------------
    # 3. Search aliases within this team only.
    #
    # An alias belonging to a player in another team
    # must not resolve to that other team's player.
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

            WHERE p.team_id = %s
              AND p.tournament_id = %s
              AND pa.normalized_alias = %s

            FOR UPDATE OF p
            """,
            (
                team_id,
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
                f"multiple players in '{team['name']}'. "
                "Please resolve the duplicate aliases."
            )

        if unique_matches:
            player = next(iter(unique_matches.values()))

    # --------------------------------------------------
    # 4. Existing player found within the team.
    # --------------------------------------------------

    if player:

        cur.execute(
            """
            UPDATE players

            SET
                is_captain = is_captain OR %s,
                is_wicketkeeper = is_wicketkeeper OR %s

            WHERE id = %s

            RETURNING
                id,
                team_id,
                tournament_id,
                name,
                normalized_name
            """,
            (
                bool(captain),
                bool(wicketkeeper),
                player["id"]
            )
        )

        return cur.fetchone()

    # --------------------------------------------------
    # 5. Create a new player within this team.
    #
    # The database constraint:
    # UNIQUE(team_id, normalized_name)
    #
    # prevents duplicate identities within the team.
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

        ON CONFLICT (team_id, normalized_name)
        DO UPDATE SET
            is_captain =
                players.is_captain OR EXCLUDED.is_captain,

            is_wicketkeeper =
                players.is_wicketkeeper OR EXCLUDED.is_wicketkeeper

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
