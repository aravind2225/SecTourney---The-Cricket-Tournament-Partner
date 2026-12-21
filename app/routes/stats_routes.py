
from flask import (
    Blueprint,
    render_template,
    redirect,
    url_for,
    flash
)

from app.services.points_service import get_points_table

from app.services.stats_service import (
    get_player_statistics,
    get_match_statistics
)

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

    # ======================================
    # MOST RUNS
    # ======================================

    most_runs = sorted(
        [p for p in stats if p["runs"] > 0],
        key=lambda x: (
            -x["runs"],
            x["player"].lower()
        )
    )

    # ======================================
    # MOST FOURS
    # ======================================

    most_fours = sorted(
        [p for p in stats if p["fours"] > 0],
        key=lambda x: (
            -x["fours"],
            x["player"].lower()
        )
    )

    # ======================================
    # MOST SIXES
    # ======================================

    most_sixes = sorted(
        [p for p in stats if p["sixes"] > 0],
        key=lambda x: (
            -x["sixes"],
            x["player"].lower()
        )
    )

    # ======================================
    # MOST WICKETS
    # ======================================

    most_wickets = sorted(
        [p for p in stats if p["wickets"] > 0],
        key=lambda x: (
            -x["wickets"],
            x["player"].lower()
        )
    )

    # ======================================
    # MOST 3-FERS
    # ======================================

    most_three_fers = sorted(
        [p for p in stats if p["three_fers"] > 0],
        key=lambda x: (
            -x["three_fers"],
            x["player"].lower()
        )
    )

    # ======================================
    # MOST 50s
    # ======================================

    most_50s = sorted(
        [p for p in stats if p["fifties"] > 0],
        key=lambda x: (
            -x["fifties"],
            -x["runs"],
            x["player"].lower()
        )
    )

    # ======================================
    # MOST DOT BALLS BOWLED
    # ======================================

    most_dot_balls = sorted(
        [p for p in stats if p["dot_balls"] > 0],
        key=lambda x: (
            -x["dot_balls"],
            x["player"].lower()
        )
    )

    # ======================================
    # BEST ECONOMY
    # Minimum 6 overs across tournament
    # ======================================

    best_economy = sorted(
        [
            p for p in stats
            if p["bowling_balls"] >= 36
        ],
        key=lambda x: (
            x["economy"],
            -x["wickets"],
            x["player"].lower()
        )
    )

    # ======================================
    # ALL LEADERBOARD CATEGORIES
    # ======================================

    categories = {

        "runs": most_runs,

        "fours": most_fours,

        "sixes": most_sixes,

        "wickets": most_wickets,

        "three_fers": most_three_fers,

        "fifties": most_50s,

        "dot_balls": most_dot_balls,

        "best_economy": best_economy

    }

    return render_template(
        "statistics.html",
        tournament=tournament,
        categories=categories
    )


# ==========================================
# MATCH STATISTICS
# ==========================================

@stats_bp.route(
    "/tournament/<int:tournament_id>/match-statistics"
)
@login_required
def match_statistics(tournament_id):

    tournament = get_owned_tournament(
        tournament_id
    )

    if not tournament:
        flash("Tournament access denied.", "danger")
        return redirect(url_for("tournament.index"))

    match_statistics = get_match_statistics(tournament_id)

    return render_template(
        "match_statistics.html",
        tournament=tournament,
        match_statistics=match_statistics
    )
