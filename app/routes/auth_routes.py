
import secrets
import hmac

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session
)

from app.services.auth_service import (
    register_user,
    authenticate_user
)


auth_bp = Blueprint("auth", __name__)


# ==========================================
# CSRF HELPERS
# ==========================================

def get_csrf_token():

    if "_csrf_token" not in session:
        session["_csrf_token"] = secrets.token_urlsafe(32)

    return session["_csrf_token"]

@auth_bp.app_context_processor
def inject_csrf_token():
    return {
        "csrf_token": get_csrf_token
    }

def validate_csrf():

    submitted = request.form.get("csrf_token", "")
    expected = session.get("_csrf_token", "")

    return bool(
        submitted
        and expected
        and hmac.compare_digest(submitted, expected)
    )


@auth_bp.before_request
def protect_auth_forms():

    if request.method == "POST":

        if not validate_csrf():

            flash(
                "Security token expired. Please try again.",
                "warning"
            )

            return redirect(
                request.referrer or url_for("auth.login")
            )


# ==========================================
# REGISTER
# ==========================================

@auth_bp.route("/register", methods=["GET", "POST"])
def register():

    if session.get("user_id"):

        return redirect(url_for("tournament.index"))

    if request.method == "POST":

        username = request.form.get(
            "username", ""
        )

        email = request.form.get(
            "email", ""
        )

        password = request.form.get(
            "password", ""
        )

        confirm_password = request.form.get(
            "confirm_password", ""
        )

        if password != confirm_password:

            flash("Passwords do not match.", "danger")

            return redirect(url_for("auth.register"))

        try:

            user_id = register_user(
                username,
                email,
                password
            )

            session.clear()

            session["user_id"] = user_id
            session.permanent = True
            get_csrf_token()

            flash(
                "Account created successfully!",
                "success"
            )

            return redirect(
                url_for("tournament.index")
            )

        except ValueError as error:

            flash(str(error), "danger")

        except Exception:

            flash(
                "Unable to create account. Please try again.",
                "danger"
            )

        return redirect(url_for("auth.register"))

    get_csrf_token()

    return render_template("auth/register.html")


# ==========================================
# LOGIN
# ==========================================

@auth_bp.route("/login", methods=["GET", "POST"])
def login():

    if session.get("user_id"):

        return redirect(url_for("tournament.index"))

    if request.method == "POST":

        email = request.form.get("email", "")
        password = request.form.get("password", "")

        user = authenticate_user(
            email,
            password
        )

        if not user:

            flash(
                "Invalid email or password.",
                "danger"
            )

            return redirect(url_for("auth.login"))

        session.clear()

        session["user_id"] = user["id"]
        session.permanent = True
        get_csrf_token()

        flash(
            f"Welcome back, {user['username']}!",
            "success"
        )

        next_url = request.args.get("next", "")

        # Only allow local relative paths.
        if (
            next_url.startswith("/")
            and not next_url.startswith("//")
            and "\\" not in next_url
        ):
            return redirect(next_url)

        return redirect(url_for("tournament.index"))

    get_csrf_token()

    return render_template("auth/login.html")


# ==========================================
# LOGOUT
# ==========================================

@auth_bp.route("/logout", methods=["POST"])
def logout():

    session.clear()

    flash(
        "You have been logged out.",
        "success"
    )

    return redirect(url_for("auth.login"))
