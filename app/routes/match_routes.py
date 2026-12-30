
import os
import json
import uuid
import re

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    current_app
)

from werkzeug.utils import secure_filename

from db import fetch_one, fetch_all

from app.services.pdf_parser import parse_pdf

from app.services.match_service import save_match

from app.services.auth_service import (
    login_required,
    get_owned_tournament,
    get_visible_tournament
)


match_bp = Blueprint("match", __name__)


# ==========================================
# UPLOAD PAGE
# ==========================================

@match_bp.route(
    "/tournament/<int:tournament_id>/upload"
)
@login_required
def upload(tournament_id):

    tournament = get_owned_tournament(
        tournament_id
    )

    if not tournament:

        flash("Tournament access denied.", "danger")

        return redirect(url_for("tournament.index"))

    return render_template(
        "upload.html",
        tournament=tournament
    )


# ==========================================
# PROCESS PDF
# ==========================================

@match_bp.route(
    "/tournament/<int:tournament_id>/upload",
    methods=["POST"]
)
@login_required
def upload_pdf(tournament_id):

    tournament = get_owned_tournament(
        tournament_id
    )

    if not tournament:

        flash("Tournament access denied.", "danger")

        return redirect(url_for("tournament.index"))

    file = request.files.get("scorecard")

    if (
        not file
        or not file.filename
        or not file.filename.lower().endswith(".pdf")
    ):

        flash("Please upload a PDF scorecard.", "danger")

        return redirect(
            url_for(
                "match.upload",
                tournament_id=tournament_id
            )
        )

    filename = secure_filename(file.filename)

    if not filename:

        flash("Invalid filename.", "danger")

        return redirect(
            url_for(
                "match.upload",
                tournament_id=tournament_id
            )
        )

    stored_name = f"{uuid.uuid4().hex}_{filename}"

    path = os.path.join(
        current_app.config["UPLOAD_FOLDER"],
        stored_name
    )

    file.save(path)

    try:

        data = parse_pdf(path)

        data["source_match_id"] = ""

        candidate = re.search(
            r"(\d{7,})",
            filename
        )

        if candidate:
            data["candidate_match_id"] = candidate.group(1)

        return render_template(
            "review.html",
            tournament=tournament,
            tournament_id=tournament_id,
            data=data,
            parsed_json=json.dumps(data, indent=2),
            pdf_filename=stored_name
        )

    except Exception as error:

        if os.path.exists(path):
            os.remove(path)

        flash(
            f"PDF extraction failed: {error}",
            "danger"
        )

        return redirect(
            url_for(
                "match.upload",
                tournament_id=tournament_id
            )
        )


# ==========================================
# SAVE MATCH
# ==========================================

@match_bp.route(
    "/tournament/<int:tournament_id>/save-match",
    methods=["POST"]
)
@login_required
def confirm_match(tournament_id):

    tournament = get_owned_tournament(
        tournament_id
    )

    if not tournament:

        flash("Tournament access denied.", "danger")

        return redirect(url_for("tournament.index"))

    try:

        data = json.loads(
            request.form["parsed_json"]
        )

        if not isinstance(data, dict):
            raise ValueError("Invalid match data.")

        filename = request.form.get("pdf_filename", "")

        # Only allow a previously uploaded PDF filename.
        if (
            not filename
            or os.path.basename(filename) != filename
        ):
            raise ValueError("Invalid PDF reference.")

        pdf_path = os.path.join(
            current_app.config["UPLOAD_FOLDER"],
            filename
        )

        if not os.path.isfile(pdf_path):
            raise ValueError("Uploaded scorecard not found.")

        save_match(
            tournament_id,
            data,
            filename
        )

        flash(
            "Match successfully saved!",
            "success"
        )

    except Exception as error:

        flash(
            f"Unable to save match: {error}",
            "danger"
        )

        return redirect(
            url_for(
                "match.upload",
                tournament_id=tournament_id
            )
        )

    return redirect(
        url_for(
            "tournament.dashboard",
            tournament_id=tournament_id
        )
    )


# ==========================================
# MATCH DETAILS
# ==========================================

@match_bp.route(
    "/tournament/<int:tournament_id>/match/<int:match_id>"
)
@login_required
def match_detail(tournament_id, match_id):

    tournament = get_visible_tournament(
        tournament_id
    )

    if not tournament:

        flash("Tournament access denied.", "danger")

        return redirect(url_for("tournament.index"))

    match = fetch_one(
        """
        SELECT
            m.*,
            t1.name AS team1,
            t2.name AS team2

        FROM matches m

        JOIN teams t1 ON t1.id = m.team1_id

        JOIN teams t2 ON t2.id = m.team2_id

        WHERE m.id = %s
        AND m.tournament_id = %s
        """,
        (match_id, tournament_id)
    )

    if not match:

        flash("Match not found.", "danger")

        return redirect(
            url_for(
                "tournament.dashboard",
                tournament_id=tournament_id
            )
        )

    innings = fetch_all(
        """
        SELECT
            i.*,
            t.name AS batting_team

        FROM innings i

        JOIN teams t ON t.id = i.batting_team_id

        WHERE i.match_id = %s

        ORDER BY i.innings_number
        """,
        (match_id,)
    )

    for item in innings:

        item["batting"] = fetch_all(
            """
            SELECT
                bp.*,
                p.name AS player_name

            FROM batting_performances bp

            JOIN players p ON p.id = bp.player_id

            WHERE bp.innings_id = %s

            ORDER BY bp.id
            """,
            (item["id"],)
        )

        item["bowling"] = fetch_all(
            """
            SELECT
                bw.*,
                p.name AS player_name

            FROM bowling_performances bw

            JOIN players p ON p.id = bw.player_id

            WHERE bw.innings_id = %s

            ORDER BY bw.id
            """,
            (item["id"],)
        )

    return render_template(
        "match_detail.html",
        tournament=tournament,
        match=match,
        innings=innings
    )
