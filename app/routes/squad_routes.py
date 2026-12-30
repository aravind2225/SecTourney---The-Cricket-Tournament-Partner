
from flask import (
    Blueprint,
    render_template,
    redirect,
    url_for,
    flash
)

from db import fetch_all

from app.services.auth_service import (
    login_required,
    get_owned_tournament,
    get_visible_tournament
)


squad_bp = Blueprint("squad", __name__)


@squad_bp.route(
    "/tournament/<int:tournament_id>/squads"
)
@login_required
def squads(tournament_id):

    tournament = get_visible_tournament(
        tournament_id
    )

    if not tournament:

        flash("Tournament access denied.", "danger")

        return redirect(url_for("tournament.index"))

    rows = fetch_all(
        """
        SELECT
            t.id AS team_id,
            t.name AS team_name,

            p.id AS player_id,
            p.name AS player_name,
            p.is_captain,
            p.is_wicketkeeper

        FROM teams t

        LEFT JOIN players p
            ON p.team_id = t.id

        WHERE t.tournament_id = %s

        ORDER BY t.name, p.name
        """,
        (tournament_id,)
    )

    teams = {}

    for row in rows:

        team_id = row["team_id"]

        if team_id not in teams:

            teams[team_id] = {
                "id": team_id,
                "name": row["team_name"],
                "players": []
            }

        if row["player_id"]:

            teams[team_id]["players"].append({

                "id": row["player_id"],

                "name": row["player_name"],

                "captain": row["is_captain"],

                "wicketkeeper": row["is_wicketkeeper"]

            })

    return render_template(
        "squads.html",
        tournament=tournament,
        teams=list(teams.values())
    )
