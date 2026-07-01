from flask import Flask, request, jsonify
from flask_cors import CORS
import numpy as np
import psycopg2
from deepface import DeepFace

app = Flask(__name__)
CORS(app)

# -------------------------------
# HOME ROUTE
# -------------------------------
@app.route('/')
def home():
    return "✅ Flask running"


# -------------------------------
# GET LECTURER NAME
# -------------------------------
@app.route('/lecturer/<int:lecturer_id>', methods=['GET'])
def get_lecturer(lecturer_id):
    try:
        conn = psycopg2.connect(
            host="localhost",
            database="smart_attendance",
            user="postgres",
            password="Hirani@2006"
        )
        cursor = conn.cursor()

        cursor.execute(
            "SELECT name FROM lecturers WHERE id = %s",
            (lecturer_id,)
        )

        data = cursor.fetchone()

        cursor.close()
        conn.close()

        if data:
            return jsonify({"name": data[0]})
        else:
            return jsonify({"error": "Lecturer not found"}), 404

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# -------------------------------
# ATTENDANCE API
# -------------------------------
@app.route('/attendance', methods=['POST'])
def take_attendance():
    try:
        print("📸 Request received")

        subject = request.form.get("subject")
        lecturer_id = int(request.form.get("lecturer_id"))
        file = request.files['image']

        image_path = "temp.jpg"
        file.save(image_path)

        conn = psycopg2.connect(
            host="localhost",
            database="smart_attendance",
            user="postgres",
            password="Hirani@2006"
        )
        cursor = conn.cursor()

        cursor.execute("SELECT student_id, embedding FROM face_embeddings")
        data = cursor.fetchall()

        known_ids = []
        known_vectors = []

        for student_id, emb in data:
            vec = np.array(emb)
            vec = vec / np.linalg.norm(vec)

            known_ids.append(student_id)
            known_vectors.append(vec)

        faces = DeepFace.represent(
            img_path=image_path,
            model_name="Facenet",
            detector_backend="mtcnn",
            enforce_detection=False
        )

        print("🔥 Faces detected:", len(faces))

        recognized_students = set()
        THRESHOLD = 0.65

        for face in faces:
            detected_vector = np.array(face["embedding"])
            detected_vector = detected_vector / np.linalg.norm(detected_vector)

            similarities = [np.dot(detected_vector, v) for v in known_vectors]

            sorted_sim = sorted(similarities, reverse=True)

            best = sorted_sim[0]
            second = sorted_sim[1] if len(sorted_sim) > 1 else 0

            if best > THRESHOLD and (best - second) > 0.05:
                idx = np.argmax(similarities)
                recognized_students.add(known_ids[idx])

        cursor.execute("SELECT COALESCE(MAX(session_id),0)+1 FROM attendance")
        session_id = cursor.fetchone()[0]

        cursor.execute("SELECT id, name FROM students")
        students_data = cursor.fetchall()

        id_to_name = {sid: name for sid, name in students_data}
        all_students = [row[0] for row in students_data]

        for sid in all_students:
            cursor.execute(
                """
                INSERT INTO attendance
                (student_id, lecturer_id, date, subject, status, session_id)
                VALUES (%s,%s,CURRENT_DATE,%s,'Absent',%s)
                """,
                (sid, lecturer_id, subject, session_id)
            )

        for sid in recognized_students:
            cursor.execute(
                """
                UPDATE attendance
                SET status='Present'
                WHERE student_id=%s AND session_id=%s
                """,
                (sid, session_id)
            )

        conn.commit()

        present = [{"id": sid, "name": id_to_name.get(sid, "")} for sid in recognized_students]
        absent_ids = list(set(all_students) - recognized_students)
        absent = [{"id": sid, "name": id_to_name.get(sid, "")} for sid in absent_ids]

        cursor.close()
        conn.close()

        print("✅ Attendance processed")

        return jsonify({
            "subject": subject,
            "present": present,
            "absent": absent,
             "session_id": session_id ,
            "total_present": len(present),
            "total_absent": len(absent)
        })

    except Exception as e:
        print("❌ ERROR:", str(e))
        return jsonify({"error": str(e)}), 500


# -------------------------------
# STUDENT LOGIN API (FIXED)
# -------------------------------
@app.route('/student-login', methods=['POST'])
def student_login():
    try:
        data = request.get_json()
        print("🔵 RAW DATA:", data)

        email = data.get("email")
        password = data.get("password")

        if not email or not password:
            return jsonify({"error": "Missing email or password"}), 400

        email = email.strip()
        password = password.strip()

        conn = psycopg2.connect(
            host="localhost",
            database="smart_attendance",
            user="postgres",
            password="Hirani@2006"
        )
        cursor = conn.cursor()

        cursor.execute("""
            SELECT id, name, roll_no, password
            FROM students
            WHERE LOWER(email) = LOWER(%s)
        """, (email,))

        student = cursor.fetchone()

        if not student:
            print("❌ USER NOT FOUND")
            return jsonify({"error": "User not found"}), 401

        db_password = student[3]

        #if password != db_password:
        #    print("❌ WRONG PASSWORD")
         #   return jsonify({"error": "Wrong password"}), 401
             # TEMP TEST
        return jsonify({
    "id": student[0],
    "name": student[1],
    "rollno": student[2]
     })  

        print("✅ LOGIN SUCCESS")

        return jsonify({
            "id": student[0],
            "name": student[1],
            "rollno": student[2]
        })

    except Exception as e:
        print("❌ ERROR:", str(e))
        return jsonify({"error": "Server error"}), 500


# -------------------------------
# STUDENT DASHBOARD API
# -------------------------------
@app.route('/student-dashboard/<int:sid>', methods=['GET'])
def student_dashboard(sid):
    try:
        conn = psycopg2.connect(
            host="localhost",
            database="smart_attendance",
            user="postgres",
            password="Hirani@2006"
        )
        cursor = conn.cursor()

        # STUDENT DETAILS
        cursor.execute(
            "SELECT name, roll_no FROM students WHERE id=%s",
            (sid,)
        )
        student = cursor.fetchone()

        if not student:
            return jsonify({"error": "Student not found"}), 404

        # OVERALL
        cursor.execute(
            """
            SELECT COUNT(*),
            SUM(CASE WHEN status='Present' THEN 1 ELSE 0 END)
            FROM attendance
            WHERE student_id=%s
            """,
            (sid,)
        )

        total, present = cursor.fetchone()
        present = present or 0
        absent = total - present
        percentage = round((present / total) * 100, 2) if total else 0

        # SUBJECTS
        cursor.execute(
            """
            SELECT subject,
            COUNT(*),
            SUM(CASE WHEN status='Present' THEN 1 ELSE 0 END)
            FROM attendance
            WHERE student_id=%s
            GROUP BY subject
            """,
            (sid,)
        )

        rows = cursor.fetchall()
        subjects = []

        for sub, t, p in rows:
            p = p or 0
            per = round((p / t) * 100, 2) if t else 0

            subjects.append({
                "subject": sub,
                "total_classes": t,
                "present": p,
                "absent": t - p,
                "percentage": per
            })

        cursor.close()
        conn.close()

        return jsonify({
            "name": student[0],
            "rollno": student[1],
            "total_classes": total,
            "present": present,
            "absent": absent,
            "overall_percentage": percentage,
            "subjects": subjects
        })

    except Exception as e:
        print("❌ DASHBOARD ERROR:", str(e))
        return jsonify({"error": str(e)}), 500
    

# -------------------------------
# UPDATE ATTENDANCE (SAVE FINAL)
# -------------------------------
@app.route('/update-attendance', methods=['POST'])
def update_attendance():
    try:
        data = request.get_json()
        print("📥 DATA RECEIVED:", data)

        session_id = data.get("session_id")   # 🔥 use existing session
        present = data.get("present", [])
        absent = data.get("absent", [])

        conn = psycopg2.connect(
            host="localhost",
            database="smart_attendance",
            user="postgres",
            password="Hirani@2006"
        )
        cursor = conn.cursor()

        # UPDATE PRESENT
        for s in present:
            sid = s.get("id")
            if sid:
                cursor.execute(
                    """
                    UPDATE attendance
                    SET status='Present'
                    WHERE student_id=%s AND session_id=%s
                    """,
                    (sid, session_id)
                )

        # UPDATE ABSENT
        for s in absent:
            sid = s.get("id")
            if sid:
                cursor.execute(
                    """
                    UPDATE attendance
                    SET status='Absent'
                    WHERE student_id=%s AND session_id=%s
                    """,
                    (sid, session_id)
                )

        conn.commit()
        cursor.close()
        conn.close()

        print("✅ Attendance updated")

        return jsonify({
            "message": "Attendance updated successfully"
        })

    except Exception as e:
        print("❌ UPDATE ERROR:", str(e))
        return jsonify({"error": str(e)}), 500


# -------------------------------
# RUN SERVER
# -------------------------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)