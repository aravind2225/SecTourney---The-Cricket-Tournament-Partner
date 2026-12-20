
from flask import (
    Blueprint,
    render_template,
    redirect,
    url_for,
    flash
)

from app.services.points_service import get_points_table

from app.services.stats_service import get_player_statistics

from app.services.auth_service import (
    login_required,
    get_owned_tournament
)


stats_bp = Blueprint("stats", __name__)


# ==========================================
# POINTS TABLE
# ==========================================

@stats_bp.route(
    "/tournament/<int:tournament_id>/points"
)
@login_required
def points(tournament_id):

    tournament = get_owned_tournament(
        tournament_id
    )

    if not tournament:

        flash("Tournament access denied.", "danger")

        return redirect(url_for("tournament.index"))

    table = get_points_table(tournament_id)

    return render_template(
        "points.html",
        tournament=tournament,
        table=table
    )


# ==========================================
# PLAYER STATISTICS
# ==========================================

@stats_bp.route(
    "/tournament/<int:tournament_id>/stats"
)
@login_required
def statistics(tournament_id):

    tournament = get_owned_tournament(
        tournament_id
    )

    if not tournament:

        flash("Tournament access denied.", "danger")

        return redirect(url_for("tournament.index"))

    stats = get_player_statistics(
        tournament_id
    )

    categories = {

        "runs": sorted(
            [p for p in stats if p["runs"] > 0],
            key=lambda x: (
                -x["runs"],
                x["player"].lower()
            )
        ),

        "fours": sorted(
            [p for p in stats if p["fours"] > 0],
            key=lambda x: (
                -x["fours"],
                x["player"].lower()
            )
        ),

        "sixes": sorted(
            [p for p in stats if p["sixes"] > 0],
            key=lambda x: (
                -x["sixes"],
                x["player"].lower()
            )
        ),

        "wickets": sorted(
            [p for p in stats if p["wickets"] > 0],
            key=lambda x: (
                -x["wickets"],
                x["player"].lower()
            )
        ),

        "three_fers": sorted(
            [p for p in stats if p["three_fers"] > 0],
            key=lambda x: (
                -x["three_fers"],
                x["player"].lower()
            )
        )
    }

    return render_template(
        "statistics.html",
        tournament=tournament,
        categories=categories
    )
