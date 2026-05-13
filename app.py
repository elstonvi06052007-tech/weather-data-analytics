from __future__ import annotations

import os

from flask import Flask, flash, redirect, render_template, request, session, url_for

from auth_security import (
    ALLOWED_LOGIN_EMAIL,
    credentials_valid,
    issue_new_session_token,
    revoke_active_session_if_this,
    session_token_is_current,
)
from weather_data import build_dashboard_payload, dashboard_json_for_template

# -----------------------------------------------------------------------------
# Flask application
# -----------------------------------------------------------------------------
app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("FLASK_SECRET_KEY", "change-this-in-production-use-env-var")


def _session_fully_valid() -> bool:
    """True when this browser holds the one active server-side session."""
    if not session.get("logged_in"):
        return False
    return session_token_is_current(session.get("session_token"))


def _valid_email(value: str) -> bool:
    """Basic email shape check (does not guarantee deliverability)."""
    if not value or "@" not in value:
        return False
    parts = value.split("@")
    if len(parts) != 2 or not parts[0] or not parts[1] or "." not in parts[1]:
        return False
    local, domain = parts[0], parts[1]
    if len(local) > 64 or len(domain) > 255:
        return False
    return True


def _valid_password_input(password: str) -> bool:
    """Basic password checks: length and no leading/trailing-only spaces."""
    if len(password) < 6 or len(password) > 128:
        return False
    return password == password.strip()


@app.route("/")
def index():
    """Landing page: hero, features, analytics preview, footer."""
    return render_template("index.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    """
    Single-user login. Credentials are verified only on the server (auth_security).
    A new login revokes any previous session (one active session globally).
    """
    if request.method == "POST":
        email = (request.form.get("email") or "").strip()
        password = request.form.get("password") or ""

        if not email and not password:
            err = "Please enter your email and password."
        elif not email:
            err = "Please enter your email address."
        elif not password:
            err = "Please enter your password."
        elif not _valid_email(email):
            err = "Please enter a valid email address (e.g. name@example.com)."
        elif not _valid_password_input(password):
            err = "Password must be between 6 and 128 characters (no leading or trailing spaces)."
        elif not credentials_valid(email, password):
            # Generic message — do not reveal whether the email exists.
            err = "Invalid email or password. Access denied."
        else:
            session.clear()
            token = issue_new_session_token()
            session["logged_in"] = True
            session["user_email"] = ALLOWED_LOGIN_EMAIL
            session["session_token"] = token
            session.permanent = True
            flash("Login successful. Welcome to your dashboard.", "success")
            return redirect(url_for("dashboard"))

        return render_template("login.html", error=err)

    if _session_fully_valid():
        return redirect(url_for("dashboard"))
    # Drop superseded or invalid cookies so the next POST starts clean.
    if session.get("logged_in") or session.get("session_token"):
        session.clear()
    return render_template("login.html")


@app.route("/logout")
def logout():
    """End this session and clear the single active login slot if it was this client."""
    revoke_active_session_if_this(session.get("session_token"))
    session.clear()
    flash("You have been signed out.", "info")
    return redirect(url_for("login"))


@app.route("/signup")
def signup():
    """Registration page: client-side validation in static/js/script.js."""
    return render_template("signup.html")


@app.route("/dashboard")
def dashboard():
    """
    Analytics dashboard backed by `dataset.xlsx`.
    Requires the active server-side session token (single concurrent login).
    """
    if not session.get("logged_in"):
        return redirect(url_for("login"))

    if not session_token_is_current(session.get("session_token")):
        flash(
            "Your session was ended because this account signed in from another location or browser.",
            "warning",
        )
        session.pop("logged_in", None)
        session.pop("session_token", None)
        session.pop("user_email", None)
        return redirect(url_for("login"))

    payload = build_dashboard_payload()
    dash_json = dashboard_json_for_template(payload)
    return render_template(
        "dashboard.html",
        dash=payload,
        dash_json=dash_json,
        user_email=session.get("user_email", ALLOWED_LOGIN_EMAIL),
    )


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
