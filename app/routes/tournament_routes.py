
from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session
)

from db import fetch_one, fetch_all, get_connection

from app.services.points_service import get_points_table

from app.services.stats_service import (
    get_player_statistics,
    get_cap_leaders
)

from app.services.auth_service import (
    login_required,
    get_owned_tournament,
    get_visible_tournament
)


tournament_bp = Blueprint("tournament", __name__)

@tournament_bp.route("/")
def landing():
    return render_template("landing.html")


# ==========================================
# USER TOURNAMENT LIST
# ==========================================

@tournament_bp.route("/my-tournaments")
@login_required
def index():

    tournaments = fetch_all(
        """
        SELECT
            t.*,
            COUNT(m.id) AS match_count

        FROM tournaments t

        LEFT JOIN matches m
            ON m.tournament_id = t.id

        WHERE t.user_id = %s

        GROUP BY t.id

        ORDER BY t.id DESC
        """,
        (session["user_id"],)
    )

    return render_template(
        "index.html",
        tournaments=tournaments
    )

# ==========================================
# DISCOVER ALL TOURNAMENTS
# ==========================================

@tournament_bp.route("/discover-tournaments")
@login_required
def discover_tournaments():

    search_query = request.args.get("q", "").strip()

    tournaments = fetch_all(
        """
        SELECT
            t.id,
            t.name,
            t.format,
            t.overs,
            u.username AS owner_name,
            COUNT(DISTINCT m.id)::INTEGER AS match_count,
            COUNT(DISTINCT tm.id)::INTEGER AS team_count

        FROM tournaments t

        JOIN users u
            ON u.id = t.user_id

        LEFT JOIN matches m
            ON m.tournament_id = t.id

        LEFT JOIN teams tm
            ON tm.tournament_id = t.id

        WHERE (
            %s = ''
            OR t.name ILIKE %s
        )

        GROUP BY t.id, u.username

        ORDER BY t.id DESC
        """,
        (
            search_query,
            f"%{search_query}%"
        )
    )

    return render_template(
        "discover_tournaments.html",
        tournaments=tournaments,
        search_query=search_query
    )


# ==========================================
# CREATE TOURNAMENT
# ==========================================

@tournament_bp.route(
    "/tournament/create",
    methods=["POST"]
)
@login_required
def create_tournament():

    name = request.form.get(
        "name", ""
    ).strip()

    if not name:

        flash("Tournament name is required.", "danger")

        return redirect(url_for("tournament.index"))

    try:

        overs = int(request.form.get("overs", 20))

        win_points = int(
            request.form.get("win_points", 2)
        )

        if not 1 <= overs <= 100:
            raise ValueError("Invalid overs.")

        if win_points < 0:
            raise ValueError("Invalid points.")

        with get_connection() as conn:

            with conn.cursor() as cur:

                cur.execute(
                    """
                    INSERT INTO tournaments (
                        user_id,
                        name,
                        format,
                        overs,
                        win_points
                    )

                    VALUES (%s, %s, %s, %s, %s)

                    RETURNING id
                    """,
                    (
                        session["user_id"],
                        name,
                        request.form.get("format", "T20"),
                        overs,
                        win_points
                    )
                )

                tournament_id = cur.fetchone()["id"]

        flash(
            "Tournament created successfully!",
            "success"
        )

        return redirect(
            url_for(
                "tournament.dashboard",
                tournament_id=tournament_id
            )
        )

    except (ValueError, TypeError) as error:

        flash(str(error), "danger")

        return redirect(url_for("tournament.index"))


# ==========================================
# TOURNAMENT DASHBOARD
# ==========================================

@tournament_bp.route(
    "/tournament/<int:tournament_id>"
)
@login_required
def dashboard(tournament_id):

    tournament = get_visible_tournament(
        tournament_id
    )

    if not tournament:

        flash(
            "Tournament not found or access denied.",
            "danger"
        )

        return redirect(url_for("tournament.index"))

    matches = fetch_all(
        """
        SELECT
            m.*,
            t1.name AS team1,
            t2.name AS team2

        FROM matches m

        JOIN teams t1
            ON t1.id = m.team1_id

        JOIN teams t2
            ON t2.id = m.team2_id

        WHERE m.tournament_id = %s

        ORDER BY m.id DESC
        """,
        (tournament_id,)
    )

    points = get_points_table(tournament_id)

    stats = get_player_statistics(tournament_id)

    orange_cap, purple_cap = get_cap_leaders(
        tournament_id
    )
    can_manage = (
    tournament["user_id"] == session["user_id"]
    )
    return render_template(
        "dashboard.html",

        tournament=tournament,

        matches=matches,

        points=points,

        total_runs=sum(x["runs"] for x in stats),

        total_wickets=sum(x["wickets"] for x in stats),

        orange_cap=orange_cap,

        purple_cap=purple_cap,
        can_manage=can_manage
    )
