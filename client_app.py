from datetime import datetime
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash,
)
import requests

app = Flask(__name__, template_folder="templates")
app.secret_key = "very_secret_flask_key"

GATEWAY_URL = "http://127.0.0.1:8000"


# ----------------------------
#  GLOBAL VARIABLES FOR TEMPLATES
# ----------------------------
@app.context_processor
def inject_common():
    return {
        "token": session.get("token"),
        "username": session.get("username"),
    }


# ----------------------------
#  ROUTES
# ----------------------------
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        payload = {
            "username": request.form["username"],
            "password": request.form["password"],
        }
        resp = requests.post(f"{GATEWAY_URL}/auth/register", json=payload)
        if resp.status_code == 201:
            flash("Rejestracja udana – możesz się zalogować.", "success")
            return redirect(url_for("login"))
        else:
            flash("Błąd rejestracji.", "error")
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        data = {
            "username": request.form["username"],
            "password": request.form["password"],
        }
        resp = requests.post(f"{GATEWAY_URL}/auth/login", data=data)
        if resp.status_code == 200:
            token = resp.json()["access_token"]
            session["token"] = token
            session["username"] = data["username"]
            flash("Zalogowano.", "success")
            return redirect(url_for("index"))
        else:
            flash("Błędny login lub hasło.", "error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Wylogowano.", "success")
    return redirect(url_for("index"))


def auth_headers():
    token = session.get("token")
    return {"Authorization": f"Bearer {token}"} if token else {}


@app.route("/subjects", methods=["GET", "POST"])
def subjects():
    if "token" not in session:
        flash("Najpierw się zaloguj.", "error")
        return redirect(url_for("login"))

    if request.method == "POST":
        name = request.form["name"]
        requests.post(f"{GATEWAY_URL}/subjects", json={"name": name}, headers=auth_headers())

    resp = requests.get(f"{GATEWAY_URL}/subjects", headers=auth_headers())
    subjects = resp.json() if resp.status_code == 200 else []

    return render_template("subjects.html", subjects=subjects)


@app.route("/subjects/delete/<int:subject_id>", methods=["POST"])
def delete_subject(subject_id):
    requests.delete(f"{GATEWAY_URL}/subjects/{subject_id}", headers=auth_headers())
    return redirect(url_for("subjects"))


@app.route("/tasks", methods=["GET", "POST"])
def tasks():
    if "token" not in session:
        flash("Najpierw się zaloguj.", "error")
        return redirect(url_for("login"))

    subjects_resp = requests.get(f"{GATEWAY_URL}/subjects", headers=auth_headers())
    subjects = subjects_resp.json() if subjects_resp.status_code == 200 else []

    if request.method == "POST":
        payload = {
            "title": request.form["title"],
            "description": request.form.get("description", ""),
            "subject_id": int(request.form["subject_id"]),
            "deadline": datetime.fromisoformat(request.form["deadline"]).isoformat(),
        }
        requests.post(f"{GATEWAY_URL}/tasks", json=payload, headers=auth_headers())

    tasks_resp = requests.get(f"{GATEWAY_URL}/tasks", headers=auth_headers())
    tasks = tasks_resp.json() if tasks_resp.status_code == 200 else []
    return render_template("tasks.html", subjects=subjects, tasks=tasks)


@app.route("/tasks/delete/<int:task_id>", methods=["POST"])
def delete_task(task_id):
    requests.delete(f"{GATEWAY_URL}/tasks/{task_id}", headers=auth_headers())
    return redirect(url_for("tasks"))


@app.route("/logs")
def logs():
    resp = requests.get(f"{GATEWAY_URL}/logs?limit=200")
    logs = resp.json() if resp.status_code == 200 else []
    return render_template("logs.html", logs=logs)


if __name__ == "__main__":
    app.run(port=5000)
