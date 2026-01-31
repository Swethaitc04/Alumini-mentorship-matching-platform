from flask import Flask, render_template, request, redirect, session
from db_config import get_db_connection

app = Flask(__name__)
app.secret_key = "your_secret_key_here"


@app.route("/")
def home():
    return render_template("home.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        role = request.form["role"]
        email = request.form["email"]
        password = request.form["password"]

        db = get_db_connection()
        cursor = db.cursor(dictionary=True)

        if role == "student":
            cursor.execute(
                "SELECT * FROM students WHERE email=%s AND password=%s",
                (email, password)
            )
        elif role == "mentor":
            cursor.execute(
                "SELECT * FROM mentors WHERE email=%s AND password=%s",
                (email, password)
            )
        elif role == "admin":
            cursor.execute(
                "SELECT * FROM admin WHERE username=%s AND password=%s",
                (email, password)
            )
        else:
            return "Invalid role"

        user = cursor.fetchone()
        cursor.close()
        db.close()

        if user:
            session["user_id"] = user["id"]
            session["role"] = role
            session["user_name"] = user.get("name", "Admin")
            return redirect(f"/dashboard/{role}")

        return "Invalid credentials"

    return render_template("login.html")


@app.route("/signup/student", methods=["GET", "POST"])
def signup_student():
    if request.method == "POST":
        db = get_db_connection()
        cursor = db.cursor()
        cursor.execute("""
            INSERT INTO students (name, email, password, qualification, interests)
            VALUES (%s,%s,%s,%s,%s)
        """, (
            request.form["name"],
            request.form["email"],
            request.form["password"],
            request.form["qualification"],
            request.form["interests"]
        ))
        db.commit()
        cursor.close()
        db.close()
        return redirect("/login")
    return render_template("signup_student.html")


@app.route("/signup/mentor", methods=["GET", "POST"])
def signup_mentor():
    if request.method == "POST":
        db = get_db_connection()
        cursor = db.cursor()
        cursor.execute("""
            INSERT INTO mentors (name, email, password, expertise, experience)
            VALUES (%s,%s,%s,%s,%s)
        """, (
            request.form["name"],
            request.form["email"],
            request.form["password"],
            request.form["expertise"],
            request.form["experience"]
        ))
        db.commit()
        cursor.close()
        db.close()
        return redirect("/login")
    return render_template("signup_mentor.html")


@app.route("/dashboard/student")
def dashboard_student():
    if session.get("role") != "student":
        return redirect("/login")

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)


    cursor.execute("SELECT id, name, expertise FROM mentors")
    mentors = cursor.fetchall()


    cursor.execute("""
        SELECT r.status, r.meeting_date, r.meeting_time, m.name AS mentor_name
        FROM mentorship_requests r
        LEFT JOIN mentors m ON r.mentor_id = m.id
        WHERE r.student_id=%s
    """, (session["user_id"],))
    meetings = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        "dashboard_student.html",
        user_name=session["user_name"],
        mentors=mentors,
        meetings=meetings
    )


@app.route("/request_mentor", methods=["POST"])
def request_mentor():
    if session.get("role") != "student":
        return redirect("/login")

    student_id = session["user_id"]
    mentor_id = request.form["mentor_id"]
    area_of_interest = request.form["area_of_interest"]

    db = get_db_connection()
    cursor = db.cursor()
    cursor.execute("""
        INSERT INTO mentorship_requests (student_id, mentor_id, area_of_interest)
        VALUES (%s,%s,%s)
    """, (student_id, mentor_id, area_of_interest))
    db.commit()
    cursor.close()
    db.close()

    return redirect("/dashboard/student")



@app.route("/dashboard/mentor")
def dashboard_mentor():
    if session.get("role") != "mentor":
        return redirect("/login")

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT mr.id, s.name AS student_name, mr.area_of_interest
        FROM mentorship_requests mr
        JOIN students s ON s.id = mr.student_id
        WHERE mr.mentor_id=%s AND mr.status='pending'
    """, (session["user_id"],))
    requests = cursor.fetchall()

    cursor.execute("""
        SELECT s.name AS student_name, mr.meeting_date, mr.meeting_time
        FROM mentorship_requests mr
        JOIN students s ON s.id = mr.student_id
        WHERE mr.mentor_id=%s AND mr.status='accepted'
    """, (session["user_id"],))
    meetings = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        "dashboard_mentor.html",
        user_name=session["user_name"],
        requests=requests,
        meetings=meetings
    )


@app.route("/accept_request", methods=["POST"])
def accept_request():
    if session.get("role") != "mentor":
        return redirect("/login")

    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute("""
        UPDATE mentorship_requests
        SET status='accepted',
            meeting_date=%s,
            meeting_time=%s
        WHERE id=%s
    """, (
        request.form["meeting_date"],
        request.form["meeting_time"],
        request.form["request_id"]
    ))

    db.commit()
    cursor.close()
    db.close()

    return redirect("/dashboard/mentor")


@app.route("/dashboard/admin")
def dashboard_admin():
    if session.get("role") != "admin":
        return redirect("/login")

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT * FROM students")
    students = cursor.fetchall()

    cursor.execute("SELECT * FROM mentors")
    mentors = cursor.fetchall()

    cursor.execute("""
        SELECT s.name AS student_name,
               m.name AS mentor_name,
               r.status, r.meeting_date, r.meeting_time
        FROM mentorship_requests r
        JOIN students s ON s.id = r.student_id
        JOIN mentors m ON m.id = r.mentor_id
    """)
    requests = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        "dashboard_admin.html",
        user_name="Admin",
        students=students,
        mentors=mentors,
        requests=requests
    )


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


if __name__ == "__main__":
    app.run(debug=True)
