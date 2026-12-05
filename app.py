
from flask import Flask, jsonify, render_template, request, redirect, session
from db import engine, Base, SessionLocal
from models import User, Report
from ai import analyze_resume
from werkzeug.security import generate_password_hash, check_password_hash
import PyPDF2
import docx
import json
import re
import os

from datetime import timedelta
app = Flask(__name__)

app.secret_key = os.environ["SECRET_KEY"]

app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(minutes=30)
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

app.config["SESSION_COOKIE_SECURE"] = (
    os.environ.get("FLASK_ENVIRONMENT") == "production"
)



# Create database tables
Base.metadata.create_all(bind=engine)


@app.route("/")
def home():
    if "user" in session:
        return redirect("/dashboard")
    return redirect("/login")


# SIGNUP
@app.route("/signup", methods=["GET", "POST"])
def signup():

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:
            return "Name, email, and password are required."
        
        if len(password) < 6:
            return "Password must contain at least 6 characters."

        if not re.search(r"[A-Z]", password):
            return "Password must contain an uppercase letter."

        if not re.search(r"[a-z]", password):
            return "Password must contain a lowercase letter."

        if not re.search(r"[0-9]", password):
            return "Password must contain a number."

        if not re.search(r"[^A-Za-z0-9]", password):
            return "Password must contain a special character."


        db = SessionLocal()

        try:
            existing_user = db.query(User).filter_by(
                email=email
            ).first()

            if existing_user:
                return redirect("/login")

            hashed_password = generate_password_hash(
               password,
               method="scrypt"
)

            user = User(
                name=name,
                email=email,
                password=hashed_password
            )

            db.add(user)
            db.commit()

            return redirect("/login")

        finally:
            db.close()

    return render_template("signup.html", error=None)



# LOGIN
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not email or not password:
            return "Email and password are required."

        db = SessionLocal()

        try:
            user = db.query(User).filter_by(
                email=email
            ).first()

            # Verify hashed password
            if user and check_password_hash(user.password, password):

                # Clear any previous session data
                session.clear()

                # Create new login session
                session["user"] = user.email

                # Rotate session after successful login
                session.permanent = True

                return redirect("/dashboard")

            return "Invalid email or password. Please try again."

        except Exception as e:
            print("Login Error:", str(e))
            return "Unable to login. Please try again later."

        finally:
            db.close()

    return render_template("login.html")



# DASHBOARD
@app.route("/dashboard", methods=["GET", "POST"])
def dashboard():

    print("SESSION DATA:", dict(session))

    if "user" not in session:
        print("REDIRECTING TO LOGIN")
        return redirect("/login")

    result = None

    db = SessionLocal()

    try:
        # Fetch logged-in user
        current_user = db.query(User).filter_by(
            email=session["user"]
        ).first()

        if not current_user:
            session.clear()
            return redirect("/login")

        # Get user's name
        display_name = current_user.name

        if request.method == "POST":

            user_goal = request.form.get("role", "").strip()
            resume_text = request.form.get("resume", "").strip()

            file = request.files.get("file")

            # File handling
            if file and file.filename:

                if file.filename.lower().endswith(".pdf"):
                    try:
                        pdf_reader = PyPDF2.PdfReader(file)
                        text = ""

                        for page in pdf_reader.pages:
                            text += page.extract_text() or ""

                        resume_text = text.strip()

                    except Exception as e:
                        result = {
                            "error": f"Error reading PDF file: {str(e)}"
                        }

                elif file.filename.lower().endswith(".docx"):
                    try:
                        doc = docx.Document(file)
                        text = ""

                        for para in doc.paragraphs:
                            text += para.text + "\n"

                        resume_text = text.strip()

                    except Exception as e:
                        result = {
                            "error": f"Error reading DOCX file: {str(e)}"
                        }

                else:
                    result = {
                        "error": "Only PDF and DOCX files are supported."
                    }

            # Resume analysis
            if not result:

                if not resume_text or not user_goal:
                    result = {
                        "error": "Please provide your resume and target job role."
                    }

                else:
                    try:
                        print("Sending resume to AI...")
                        print("Target role:", user_goal)

                        result = analyze_resume(resume_text, user_goal)

                        print("AI RESPONSE:", result)

                        report = Report(
                            user_id=current_user.id,
                            resume_text=resume_text,
                            result=json.dumps(result)
                        )

                        db.add(report)
                        db.commit()

                    except Exception as e:
                        db.rollback()

                        result = {
                            "error": f"AI Error: {str(e)}"
                        }

        return render_template(
            "dashboard.html",
            user=display_name,
            result=result
        )

    finally:
        db.close()


# HISTORY
@app.route("/history")
def history():

    if "user" not in session:
        return redirect("/login")

    db = SessionLocal()

    try:
        user = db.query(User).filter_by(
            email=session["user"]
        ).first()

        if not user:
            return redirect("/login")

        reports = db.query(Report).filter_by(
            user_id=user.id
        ).all()

        parsed_reports = []

        for r in reports:
            try:
                parsed_result = json.loads(r.result)
            except (json.JSONDecodeError, TypeError):
                parsed_result = {}

            parsed_reports.append({
                "resume": r.resume_text,
                "result": parsed_result
            })

        return render_template(
            "history.html",
            reports=parsed_reports,
            user=session["user"]
        )

    finally:
        db.close()


# LOGOUT
@app.route("/logout")
def logout():

    session.clear()

    return redirect("/login")





if __name__ == "__main__":
    app.run(debug=False)
