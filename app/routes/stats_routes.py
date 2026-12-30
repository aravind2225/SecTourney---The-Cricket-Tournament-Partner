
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
    get_owned_tournament,
    get_visible_tournament
)


stats_bp = Blueprint("stats", __name__)


# ==========================================
# POINTS TABLE
# ==========================================

@stats_bp.route("/tournament/<int:tournament_id>/points")
@login_required
def points(tournament_id):

    tournament = get_visible_tournament(tournament_id)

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

@stats_bp.route("/tournament/<int:tournament_id>/stats")
@login_required
def statistics(tournament_id):

    tournament = get_visible_tournament(tournament_id)

    if not tournament:
        flash("Tournament access denied.", "danger")
        return redirect(url_for("tournament.index"))

    stats = get_player_statistics(tournament_id)

    # Most Runs
    most_runs = sorted(
        [p for p in stats if p["runs"] > 0],
        key=lambda x: (-x["runs"], x["player"].lower())
    )[:10]

    # Most Fours
    most_fours = sorted(
        [p for p in stats if p["fours"] > 0],
        key=lambda x: (-x["fours"], x["player"].lower())
    )[:10]

    # Most Sixes
    most_sixes = sorted(
        [p for p in stats if p["sixes"] > 0],
        key=lambda x: (-x["sixes"], x["player"].lower())
    )[:10]

    # Most Wickets
    most_wickets = sorted(
        [p for p in stats if p["wickets"] > 0],
        key=lambda x: (-x["wickets"], x["bowling_average"], x["player"].lower())
    )[:10]

    # Most 3-Fers
    most_three_fers = sorted(
        [p for p in stats if p["three_fers"] > 0],
        key=lambda x: (-x["three_fers"], x["player"].lower())
    )[:10]

    # Most 50s
    most_50s = sorted(
        [p for p in stats if p["fifties"] > 0],
        key=lambda x: (
            -x["fifties"],
            -x["runs"],
            x["player"].lower()
        )
    )[:10]

    # Most Dot Balls
    most_dot_balls = sorted(
        [p for p in stats if p["dot_balls"] > 0],
        key=lambda x: (-x["dot_balls"], x["player"].lower())
    )[:10]

    # Best Economy: minimum 6 overs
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
    )[:10]

    # ======================================
    # NEW BATTING STATISTICS
    # ======================================

    # Best Batting Average: minimum 2 innings
    best_batting_average = sorted(
        [
            p for p in stats
            if p["batting_innings"] >= 2
            and p["average"] is not None
        ],
        key=lambda x: (
            -x["average"],
            -x["runs"],
            x["player"].lower()
        )
    )[:10]

    # Best Batting Strike Rate: minimum 30 balls
    best_batting_strike_rate = sorted(
        [
            p for p in stats
            if p["balls"] >= 30
        ],
        key=lambda x: (
            -x["strike_rate"],
            -x["runs"],
            x["player"].lower()
        )
    )[:10]

    # Best Balls per Boundary: minimum 30 balls
    # Lower ratio is better.
    best_balls_per_boundary = sorted(
        [
            p for p in stats
            if p["balls"] >= 30
            and p["boundaries"] > 0
        ],
        key=lambda x: (
            x["balls_per_boundary"],
            -x["runs"],
            x["player"].lower()
        )
    )[:10]

    # ======================================
    # NEW BOWLING STATISTICS
    # ======================================

    # Best Bowling Average: at least 1 wicket
    best_bowling_average = sorted(
        [
            p for p in stats
            if p["wickets"] > 0
        ],
        key=lambda x: (
            x["bowling_average"],
            -x["wickets"],
            x["player"].lower()
        )
    )[:10]

    # Best Bowling Strike Rate: at least 1 wicket
    best_bowling_strike_rate = sorted(
        [
            p for p in stats
            if p["wickets"] > 0
        ],
        key=lambda x: (
            x["bowling_strike_rate"],
            -x["wickets"],
            x["player"].lower()
        )
    )[:10]

    # Best Bowling Figures:
    # Highest wickets, then lowest runs conceded.
    best_bowling_figures = sorted(
        [
            p for p in stats
            if p["best_bowling_wickets"] is not None
            and p["best_bowling_wickets"] > 0
        ],
        key=lambda x: (
            -x["best_bowling_wickets"],
            x["best_bowling_runs"],
            x["player"].lower()
        )
    )[:10]

    categories = {

        "runs": most_runs,
        "fours": most_fours,
        "sixes": most_sixes,
        "wickets": most_wickets,
        "three_fers": most_three_fers,
        "fifties": most_50s,
        "dot_balls": most_dot_balls,
        "best_economy": best_economy,

        "best_batting_average": best_batting_average,
        "best_batting_strike_rate": best_batting_strike_rate,
        "best_balls_per_boundary": best_balls_per_boundary,

        "best_bowling_average": best_bowling_average,
        "best_bowling_strike_rate": best_bowling_strike_rate,
        "best_bowling_figures": best_bowling_figures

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

    tournament = get_visible_tournament(tournament_id)

    if not tournament:
        flash("Tournament access denied.", "danger")
        return redirect(url_for("tournament.index"))

    match_statistics = get_match_statistics(tournament_id)

    return render_template(
        "match_statistics.html",
        tournament=tournament,
        match_statistics=match_statistics
    )
