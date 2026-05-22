from flask import Blueprint, render_template, request, session, redirect, url_for, flash
from models.db import connect, log_activity
from models.encryption import check_password

auth = Blueprint("auth", __name__)

@auth.route("/login", methods=["GET", "POST"])
def login():
    if "user" in session:
        return redirect(url_for("main.dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        conn = connect()
        user = conn.execute(
            "SELECT * FROM users WHERE username=?", (username,)
        ).fetchone()
        conn.close()

        if user and check_password(password, user["password"]):
            session["user"] = username
            session["role"] = user["role"]
            session.permanent = True
            log_activity(username, "LOGIN", f"User logged in")
            flash(f"Welcome back, {username}! 👋", "success")
            return redirect(url_for("main.dashboard"))
        else:
            flash("Invalid username or password!", "danger")

    return render_template("login.html")

@auth.route("/logout")
def logout():
    user = session.get("user", "unknown")
    log_activity(user, "LOGOUT", "User logged out")
    session.clear()
    flash("Logged out successfully!", "info")
    return redirect(url_for("auth.login"))