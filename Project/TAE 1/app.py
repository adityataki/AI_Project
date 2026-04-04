import os
import io
import sqlite3
from datetime import datetime

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from flask import (
    Flask, render_template, request, redirect,
    url_for, send_file, flash, jsonify
)
import skfuzzy as fuzz
from skfuzzy import control as ctrl

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "students.db")

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS students (
            name TEXT NOT NULL,
            usn TEXT PRIMARY KEY,
            subject TEXT NOT NULL,
            section TEXT NOT NULL,
            attendance REAL NOT NULL,
            assignment REAL NOT NULL,
            exam REAL NOT NULL,
            score REAL NOT NULL,
            grade TEXT NOT NULL,
            timestamp TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

def _row_to_dict(row):
    return dict(row) if row else None

class FuzzyEvaluator:
    def __init__(self):
        # Inputs
        self.attendance = ctrl.Antecedent(np.arange(0, 101, 1), "attendance")
        self.assignment = ctrl.Antecedent(np.arange(0, 101, 1), "assignment")
        self.exam = ctrl.Antecedent(np.arange(0, 101, 1), "exam")
        # Output
        self.score = ctrl.Consequent(np.arange(0, 101, 1), "score")

        for var in [self.attendance, self.assignment, self.exam]:
            var["Low"] = fuzz.trimf(var.universe, [0, 0, 50])
            var["Medium"] = fuzz.trimf(var.universe, [25, 50, 75])
            var["High"] = fuzz.trimf(var.universe, [50, 100, 100])

        self.score["Poor"] = fuzz.trimf(self.score.universe, [0, 0, 40])
        self.score["Average"] = fuzz.trimf(self.score.universe, [25, 50, 75])
        self.score["Good"] = fuzz.trimf(self.score.universe, [60, 80, 100])
        self.score["Excellent"] = fuzz.trimf(self.score.universe, [80, 100, 100])

        rules = [
            ctrl.Rule(self.attendance['Low'] | self.exam['Low'] | self.assignment['Low'], self.score['Poor']),
            ctrl.Rule(self.attendance['Medium'] & self.exam['Medium'] & self.assignment['Medium'], self.score['Average']),
            ctrl.Rule(self.attendance['High'] & self.exam['High'] & self.assignment['High'], self.score['Excellent']),
            ctrl.Rule(self.attendance['Medium'] & self.exam['High'] & self.assignment['High'], self.score['Good']),
            ctrl.Rule(self.attendance['High'] & self.exam['Medium'] & self.assignment['High'], self.score['Good']),
            ctrl.Rule(self.attendance['High'] & self.exam['High'] & self.assignment['Medium'], self.score['Good']),
            ctrl.Rule(self.attendance['Medium'] & self.exam['Medium'] & self.assignment['High'], self.score['Average']),
            ctrl.Rule(self.attendance['Medium'] & self.exam['High'] & self.assignment['Medium'], self.score['Good']),
            ctrl.Rule(self.attendance['High'] & self.exam['Medium'] & self.assignment['Medium'], self.score['Good']),
        ]

        self.ctrl_sys = ctrl.ControlSystem(rules)
        self.sim = ctrl.ControlSystemSimulation(self.ctrl_sys)

    def evaluate(self, attendance, assignment, exam):
        self.sim.input["attendance"] = attendance
        self.sim.input["assignment"] = assignment
        self.sim.input["exam"] = exam
        
        try:
            self.sim.compute()
            score = float(self.sim.output["score"])
        except ValueError:
            score = (attendance + assignment + exam) / 3.0

        if score >= 80:
            grade = "Excellent"
        elif score >= 60:
            grade = "Good"
        elif score >= 40:
            grade = "Average"
        else:
            grade = "Poor"
        return score, grade

    def plot_membership(self, var_name="attendance"):
        var_map = {
            "attendance": self.attendance,
            "assignment": self.assignment,
            "exam": self.exam,
            "score": self.score,
        }
        var = var_map.get(var_name, self.attendance)
        fig, ax = plt.subplots(figsize=(6, 3))
        # Ensure smooth lines instead of jagged edges by avoiding transparency issues
        for term in var.terms:
            ax.plot(var.universe, var[term].mf, label=term, linewidth=2)
            ax.fill_between(var.universe, 0, var[term].mf, alpha=0.1)
        
        ax.set_title(f"{var_name.capitalize()} Membership Functions")
        ax.legend()
        ax.set_ylim(-0.1, 1.1)
        ax.grid(True, alpha=0.3)
        plt.tight_layout()
        return fig

def generate_pdf_report(student):
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    width, height = A4
    
    # Professional Header
    c.setFont("Helvetica-Bold", 16)
    c.drawCentredString(width / 2.0, height - 60, "SB Jain Institute of Technology, Management and Research")
    
    c.setFont("Helvetica", 14)
    c.drawCentredString(width / 2.0, height - 85, "AI-Based Student Evaluation Report")
    
    # First Divider
    c.setLineWidth(1)
    c.setStrokeColorRGB(0.7, 0.7, 0.7)
    c.line(50, height - 105, width - 50, height - 105)
    
    # Student Details
    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, height - 140, "Student Credentials")
    
    c.setFont("Helvetica", 11)
    c.drawString(50, height - 165, f"Name:")
    c.drawString(120, height - 165, f"{student['name']}")
    
    c.drawString(320, height - 165, f"USN:")
    c.drawString(380, height - 165, f"{student['usn']}")
    
    c.drawString(50, height - 185, f"Section:")
    c.drawString(120, height - 185, f"{student['section']}")
    
    c.drawString(320, height - 185, f"Subject:")
    c.drawString(380, height - 185, f"{student['subject']}")
    
    # Second Divider
    c.line(50, height - 215, width - 50, height - 215)
    
    # Marks Breakdown
    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, height - 250, "Fuzzy Performance Metrics")
    
    c.setFont("Helvetica", 11)
    c.drawString(50, height - 275, f"Attendance Score:   {student['attendance']}%")
    c.drawString(50, height - 295, f"Assignment Score:   {student['assignment']}%")
    c.drawString(50, height - 315, f"Exam Score:         {student['exam']}%")
    
    # Output Grade Box
    c.setLineWidth(1.5)
    c.setStrokeColorRGB(0.2, 0.2, 0.2)
    c.rect(50, height - 420, width - 100, 70)
    
    c.setFont("Helvetica-Bold", 15)
    c.drawString(70, height - 380, f"Final Evaluated Score: {student['score']:.2f}")
    c.drawString(320, height - 380, f"Overall Grade: {student['grade']}")
    
    # Footer
    c.setFont("Helvetica-Oblique", 9)
    c.setStrokeColorRGB(0.5, 0.5, 0.5)
    c.line(50, 70, width - 50, 70)
    c.drawString(50, 50, f"Report Generated On: {student['timestamp']}")
    c.drawCentredString(width / 2.0, 50, "Confidential AI Evaluation System")
    
    c.save()
    buf.seek(0)
    return buf

app = Flask(__name__)
app.secret_key = "secret_ai_student_sys"

# We'll re-init DB so we delete the old one with the wrong schema if it exists
if os.path.exists(DB_PATH):
    try:
        # Check if the table has 'timestamp' instead of 'created_at' and 'usn' as primary key
        conn = sqlite3.connect(DB_PATH)
        cols = [r[1] for r in conn.execute("PRAGMA table_info(students)").fetchall()]
        if 'timestamp' not in cols or 'subject' not in cols:
            conn.close()
            os.remove(DB_PATH) # old schema detected, clear it
        else:
            conn.close()
    except Exception:
        pass

with app.app_context():
    init_db()

fuzzy_system = FuzzyEvaluator()

@app.route("/")
def index():
    conn = get_db_connection()
    students_rows = conn.execute("SELECT * FROM students").fetchall()
    students = [_row_to_dict(r) for r in students_rows]
    top_students_rows = conn.execute("SELECT * FROM students ORDER BY score DESC LIMIT 5").fetchall()
    top_students = [_row_to_dict(r) for r in top_students_rows]
    conn.close()
    return render_template("index.html", students=students, top_students=top_students, result=None, search_result=None)

@app.route("/evaluate", methods=["POST"])
def evaluate():
    try:
        name = request.form["name"].strip()
        usn = request.form["usn"].strip().upper()
        subject = request.form["subject"].strip()
        section = request.form["section"].strip()
        attendance = float(request.form["attendance"])

        assignment = float(request.form["assignment"])
        exam = float(request.form["exam"])

        if not (0 <= attendance <= 100 and 0 <= assignment <= 100 and 0 <= exam <= 100):
            flash("Marks and Attendance must be between 0 and 100.", "error")
            return redirect(url_for("index"))

        score, grade = fuzzy_system.evaluate(attendance, assignment, exam)

        conn = get_db_connection()
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # Replace if exists
        conn.execute("DELETE FROM students WHERE usn=?", (usn,))
        conn.execute("""
            INSERT INTO students
            (name, usn, subject, section, attendance, assignment, exam, score, grade, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (name, usn, subject, section, attendance, assignment, exam, score, grade, timestamp))
        
        conn.commit()
        
        result_dict = {
            "name": name,
            "usn": usn,
            "subject": subject,
            "section": section,
            "score": round(score, 2),
            "grade": grade,
            "attendance": attendance,
            "assignment": assignment,
            "exam": exam
        }
        
        students_rows = conn.execute("SELECT * FROM students").fetchall()
        students = [_row_to_dict(r) for r in students_rows]
        top_students_rows = conn.execute("SELECT * FROM students ORDER BY score DESC LIMIT 5").fetchall()
        top_students = [_row_to_dict(r) for r in top_students_rows]
        conn.close()
        
        flash(f"Evaluation Complete for {name} ({usn})", "success")
        return render_template("index.html", result=result_dict, overall_result=None, students=students, top_students=top_students, search_result=None)
        
    except ValueError:
        flash("Invalid input. Please enter numeric values.", "error")
        return redirect(url_for("index"))
    except Exception as e:
        flash(f"An error occurred: {str(e)}", "error")
        return redirect(url_for("index"))

@app.route("/evaluate_overall", methods=["POST"])
def evaluate_overall():
    try:
        name = request.form["name"].strip()
        usn = request.form["usn"].strip().upper()
        section = request.form["section"].strip()
        
        subjects = ['TOC', 'AI', 'IOT', 'EH', 'CFI']
        sub_results = []
        
        total_score = 0
        total_atnd = 0
        total_assign = 0
        total_exam = 0
        
        for sub in subjects:
            attendance = float(request.form[f"attendance_{sub}"])
            assignment = float(request.form[f"assignment_{sub}"])
            exam = float(request.form[f"exam_{sub}"])
            
            # constrain checks
            if not(0 <= attendance <= 100 and 0 <= assignment <= 100 and 0 <= exam <= 100):
                flash(f"Invalid marks for {sub}.", "error")
                return redirect(url_for("index"))
                
            score, grade = fuzzy_system.evaluate(attendance, assignment, exam)
            
            total_atnd += attendance
            total_assign += assignment
            total_exam += exam
            total_score += score
            
            sub_results.append({
                "subject": sub,
                "attendance": attendance,
                "assignment": assignment,
                "exam": exam,
                "score": score,
                "grade": grade
            })
            
        overall_percentage = total_score / 5.0
        
        if overall_percentage >= 80:
            overall_grade = "Excellent"
        elif overall_percentage >= 60:
            overall_grade = "Good"
        elif overall_percentage >= 40:
            overall_grade = "Average"
        else:
            overall_grade = "Poor"
            
        # Save overarching metadata directly into the Database so searches/reports still sort of work
        avg_atnd = total_atnd / 5.0
        avg_assign = total_assign / 5.0
        avg_exam = total_exam / 5.0
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        conn = get_db_connection()
        conn.execute("DELETE FROM students WHERE usn=?", (usn,))
        conn.execute("""
            INSERT INTO students
            (name, usn, subject, section, attendance, assignment, exam, score, grade, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (name, usn, "OVERALL", section, avg_atnd, avg_assign, avg_exam, overall_percentage, overall_grade, timestamp))
        conn.commit()
        
        students_rows = conn.execute("SELECT * FROM students").fetchall()
        students = [_row_to_dict(r) for r in students_rows]
        top_students_rows = conn.execute("SELECT * FROM students ORDER BY score DESC LIMIT 5").fetchall()
        top_students = [_row_to_dict(r) for r in top_students_rows]
        conn.close()
        
        overall_result = {
            "name": name,
            "usn": usn,
            "section": section,
            "percentage": overall_percentage,
            "grade": overall_grade,
            "subjects": sub_results
        }
        
        flash("Overall Evaluation Complete!", "success")
        return render_template(
            "index.html",
            result=None,
            overall_result=overall_result,
            students=students,
            top_students=top_students,
            search_result=None
        )
        
    except ValueError:
        flash("Invalid input. Please ensure all fields are filled with numbers.", "error")
        return redirect(url_for("index"))
    except Exception as e:
        flash(f"An error occurred: {str(e)}", "error")
        return redirect(url_for("index"))

@app.route("/search", methods=["POST"])
def search():
    """Search a student by USN submitted from the search form."""
    usn = request.form.get("usn", "").strip().upper()
    if not usn:
        flash("Please enter a USN to search.", "error")
        return redirect(url_for("index"))

    conn = get_db_connection()
    row = conn.execute("SELECT * FROM students WHERE usn = ?", (usn,)).fetchone()
    students_rows = conn.execute("SELECT * FROM students").fetchall()
    students = [_row_to_dict(r) for r in students_rows]
    top_students_rows = conn.execute("SELECT * FROM students ORDER BY score DESC LIMIT 5").fetchall()
    top_students = [_row_to_dict(r) for r in top_students_rows]
    conn.close()

    if row:
        search_result = _row_to_dict(row)
        return render_template(
            "index.html",
            students=students,
            top_students=top_students,
            result=None,
            overall_result=None,
            search_result=search_result,
        )

    flash("Student not found", "error")
    return redirect(url_for("index"))


@app.route("/delete/<path:usn>", methods=["POST"])
def delete_student(usn):
    try:
        conn = get_db_connection()
        conn.execute("DELETE FROM students WHERE usn=?", (usn.upper(),))
        conn.commit()
        conn.close()
        flash(f"Student record for USN {usn} was successfully deleted.", "success")
    except Exception as e:
        flash(f"Error deleting record: {str(e)}", "error")
    return redirect(url_for("index"))

@app.route("/delete_all", methods=["POST"])
def delete_all_students():
    try:
        conn = get_db_connection()
        conn.execute("DELETE FROM students")
        conn.commit()
        conn.close()
        flash("All student records were successfully deleted.", "success")
    except Exception as e:
        flash(f"Error deleting records: {str(e)}", "error")
    return redirect(url_for("view_all_students"))

@app.route("/students")
def view_all_students():
    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM students ORDER BY timestamp DESC").fetchall()
    students = [_row_to_dict(r) for r in rows]
    conn.close()
    return render_template("database.html", students=students)

@app.route("/report")
def report():
    usn = request.args.get("usn")
    if not usn:
        return "Missing USN", 400
    usn = usn.strip().upper()
    conn = get_db_connection()
    student_row = conn.execute("SELECT * FROM students WHERE usn=?", (usn,)).fetchone()
    conn.close()
    if not student_row:
        return "Student not found", 404
    
    pdf_buf = generate_pdf_report(_row_to_dict(student_row))
    return send_file(
        pdf_buf,
        as_attachment=True,
        download_name=f"report_{usn}.pdf",
        mimetype="application/pdf"
    )

@app.route("/membership-plot")
def membership_plot():
    # expects 'var' arg: attendance, assignment, exam, score
    var = request.args.get("var", "attendance")
    try:
        fig = fuzzy_system.plot_membership(var)
        buf = io.BytesIO()
        fig.savefig(buf, format="png", bbox_inches='tight')
        plt.close(fig)
        buf.seek(0)
        return send_file(buf, mimetype="image/png")
    except Exception as e:
        return str(e), 500

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)