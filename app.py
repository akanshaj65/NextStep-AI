from flask import Flask, render_template, request, session, redirect, flash
from services.granite import generate_learning_plan, generate_quiz
from dotenv import load_dotenv
import json
import re
import os
from database import users
import bcrypt

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "nextstep-ai-secret-key-fallback")


@app.route("/")
def home():
    return render_template("index.html")

@app.route("/register")
def register_page():

    return render_template("register.html")


@app.route("/register", methods=["POST"])
def register():

    name = request.form["name"]

    email = request.form["email"]

    password = request.form["password"]

    if users.find_one({"email": email}):
        flash("An account with this email already exists.", "error")
        return redirect("/register")

    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt())

    users.insert_one({

    "name": name,
    "email": email,
    "password": hashed,

    "skills": "",
    "role": "",
    "hours": "",

    "roadmap": [],
    "projects": [],
    "skill_gap": [],
    "interview": [],
    "quiz": [],
    "completed_weeks": []

    })

    return redirect("/login")
@app.route("/login")
def login_page():
    return render_template("login.html")


@app.route("/login", methods=["POST"])
def login():
    email = request.form["email"]
    password = request.form["password"]

    user = users.find_one({"email": email})

    if user and bcrypt.checkpw(password.encode(), user["password"]):
        session["user"] = str(user["_id"])

        session["profile"] = {
            "name": user["name"],
            "email": user["email"],
            "skills": user.get("skills", ""),
            "role": user.get("role", ""),
            "hours": user.get("hours", "")
        }

        session["roadmap"] = user.get("roadmap", [])
        session["projects"] = user.get("projects", [])
        session["skill_gap"] = user.get("skill_gap", [])
        session["interview"] = user.get("interview", [])
        session["quiz"] = user.get("quiz", [])
        session["completed_weeks"] = user.get("completed_weeks", [])

        if user.get("roadmap"):
            return redirect("/dashboard")
        else:
            return redirect("/onboarding")

    flash("Invalid email or password. Please try again.", "error")
    return redirect("/login")


@app.route("/onboarding")
def onboarding():
    return render_template("onboarding.html")




@app.route("/generate", methods=["POST"])
def generate():

    if "user" not in session:
        return redirect("/login")

    profile = session.get("profile", {})

    profile["name"] = request.form["name"]
    profile["skills"] = request.form["skills"]
    profile["role"] = request.form["role"]
    profile["hours"] = request.form["hours"]

    session["profile"] = profile

    try:

        response = generate_learning_plan(profile)
        print("[DEBUG] Raw AI response:", response[:500])

        match = re.search(r"\{.*\}", response, re.DOTALL)

        if match:

            data = json.loads(match.group())

            session["roadmap"] = data.get("roadmap", [])
            session["projects"] = data.get("projects", [])
            session["skill_gap"] = data.get("skill_gap", [])
            session["interview"] = data.get("interview_questions", [])

            email = session["profile"]["email"]

            users.update_one(
                {"email": email},
                {
                    "$set": {
                        "skills": profile["skills"],
                        "role": profile["role"],
                        "hours": profile["hours"],
                        "roadmap": session["roadmap"],
                        "projects": session["projects"],
                        "skill_gap": session["skill_gap"],
                        "interview": session["interview"]
                    }
                }
            )

            print("[DEBUG] Roadmap saved. Weeks:", len(session["roadmap"]))

        else:

            print("[ERROR] No JSON found in AI response. Full response:", response)
            session["roadmap"] = []
            session["projects"] = []
            session["skill_gap"] = []
            session["interview"] = []

    except json.JSONDecodeError as e:
        print("[ERROR] JSON parse failed:", e)
        print("[ERROR] Raw response was:", response)
        session["roadmap"] = []
        session["projects"] = []
        session["skill_gap"] = []
        session["interview"] = []

    except Exception as e:
        import traceback
        print("[ERROR] generate() crashed:", traceback.format_exc())
        session["roadmap"] = []
        session["projects"] = []
        session["skill_gap"] = []
        session["interview"] = []

    return render_template("loading.html")
@app.route("/dashboard")
def dashboard():

    if "user" not in session:
        return redirect("/login")

    roadmap = session.get("roadmap", [])

    completed = session.get("completed_weeks", [])

    progress = 0

    if len(roadmap) > 0:
        progress = int((len(completed) / len(roadmap)) * 100)

    return render_template(
        "dashboard.html",
        profile=session.get("profile"),
        roadmap=roadmap,
        projects=session.get("projects"),
        skill_gap=session.get("skill_gap"),
        interview=session.get("interview"),
        quiz=session.get("quiz"),
        completed=completed,
        progress=progress
    )
@app.route("/toggle-progress/<int:week>")
def toggle_progress(week):

    if "user" not in session:
        return redirect("/login")

    completed = session.get("completed_weeks", [])

    if week in completed:
        completed.remove(week)
    else:
        completed.append(week)

    session["completed_weeks"] = completed

    users.update_one(
        {"email": session["profile"]["email"]},
        {
            "$set": {
                "completed_weeks": completed
            }
        }
    )

    return redirect("/dashboard")
@app.route("/generate-quiz")
def generate_quiz_route():

    if "user" not in session:
        return redirect("/login")

    profile = session.get("profile")

    if not profile:
        return redirect("/onboarding")

    try:

        response = generate_quiz(profile)
        print("[DEBUG] Raw quiz response:", response[:500])

        match = re.search(r"\{.*\}", response, re.DOTALL)

        if match:

            data = json.loads(match.group())
            session["quiz"] = data.get("quiz", [])
            print("[DEBUG] Quiz questions generated:", len(session["quiz"]))
            users.update_one(
                {"email": session["profile"]["email"]},
                {"$set": {"quiz": session["quiz"]}}
            )

        else:
            print("[ERROR] No JSON in quiz response. Full response:", response)
            session["quiz"] = []

    except json.JSONDecodeError as e:
        print("[ERROR] Quiz JSON parse failed:", e)
        session["quiz"] = []

    except Exception as e:
        import traceback
        print("[ERROR] generate_quiz_route crashed:", traceback.format_exc())
        session["quiz"] = []

    return redirect("/dashboard")
@app.route("/submit-quiz", methods=["POST"])
def submit_quiz():

    quiz = session.get("quiz", [])

    score = 0

    results = []

    for i, q in enumerate(quiz):

        
        correct_answer = (q.get("correct") or q.get("answer") or "").strip()
        user_answer = request.form.get(f"q{i}", "").strip()
        is_correct = user_answer.lower() == correct_answer.lower()

        if is_correct:
            score += 1

        results.append({

            "question": q["question"],

            "options": q["options"],

            "selected": user_answer,

            "correct": correct_answer,

            "explanation": q.get("explanation", ""),

            "is_correct": is_correct

        })

    return render_template(

        "quiz_result.html",

        results=results,

        score=score,

        total=len(quiz)

    )

@app.route("/logout")
def logout():

    session.clear()

    return redirect("/login")


if __name__ == "__main__":
    port = int(os.getenv("PORT", 8080))
    app.run(host="0.0.0.0", port=port, debug=False)