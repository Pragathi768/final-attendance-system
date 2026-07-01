import numpy as np
import psycopg2
from deepface import DeepFace

# -------------------------------
# CONNECT TO DATABASE
# -------------------------------
conn = psycopg2.connect(
    host="localhost",
    database="smart_attendance",
    user="postgres",
    password="Hirani@2006"
)

cursor = conn.cursor()

# -------------------------------
# 1️⃣ INPUT SUBJECT
# -------------------------------
subject = input("Enter subject: ")
lecturer_id = 1

# -------------------------------
# 2️⃣ LOAD EMBEDDINGS
# -------------------------------
cursor.execute("SELECT student_id, embedding FROM face_embeddings")
data = cursor.fetchall()

known_ids = []
known_vectors = []

for student_id, emb in data:
    vec = np.array(emb)
    vec = vec / np.linalg.norm(vec)   # normalize
    known_ids.append(student_id)
    known_vectors.append(vec)

if not known_vectors:
    print("No embeddings found!")
    exit()

# -------------------------------
# 3️⃣ LOAD IMAGE
# -------------------------------
image_path = r"C:\Users\hiran\OneDrive\Desktop\group attendance\uploads\cp1.jpg"

faces = DeepFace.represent(
    img_path=image_path,
    model_name="Facenet",
    detector_backend="retinaface",   # 🔥 ADD THIS
    enforce_detection=False
)
print("Total faces detected:", len(faces))

recognized_students = set()
THRESHOLD = 0.6   # 🔥 relaxed threshold

# -------------------------------
# 4️⃣ FACE MATCHING (IMPROVED)
# -------------------------------
for face in faces:

    detected_vector = np.array(face["embedding"])
    detected_vector = detected_vector / np.linalg.norm(detected_vector)

    similarities = [
        np.dot(detected_vector, v)
        for v in known_vectors
    ]

    sorted_sim = sorted(similarities, reverse=True)

    best_similarity = sorted_sim[0]
    second_best = sorted_sim[1] if len(sorted_sim) > 1 else 0

    print("Best:", round(best_similarity, 3),
          "Second:", round(second_best, 3))

    # 🔥 improved condition
    if best_similarity > THRESHOLD and (best_similarity - second_best) > 0.02:

        match_index = np.argmax(similarities)
        student_id = known_ids[match_index]

        if student_id not in recognized_students:
            recognized_students.add(student_id)
            print("✅ Detected student:", student_id)

    else:
        print("❌ Unknown face detected")

# -------------------------------
# 5️⃣ CREATE SESSION
# -------------------------------
cursor.execute("SELECT COALESCE(MAX(session_id), 0) + 1 FROM attendance")
session_id = cursor.fetchone()[0]

print("Session ID:", session_id)

# -------------------------------
# 6️⃣ GET ALL STUDENTS
# -------------------------------
cursor.execute("SELECT id FROM students")
all_students = [row[0] for row in cursor.fetchall()]

# -------------------------------
# 7️⃣ INSERT ALL AS ABSENT
# -------------------------------
for sid in all_students:
    cursor.execute(
        """
        INSERT INTO attendance (student_id, lecturer_id, date, subject, status, session_id)
        VALUES (%s, %s, CURRENT_DATE, %s, 'Absent', %s)
        """,
        (sid, lecturer_id, subject, session_id)
    )

# -------------------------------
# 8️⃣ UPDATE PRESENT STUDENTS
# -------------------------------
for student_id in recognized_students:
    cursor.execute(
        """
        UPDATE attendance
        SET status = 'Present'
        WHERE student_id = %s AND session_id = %s
        """,
        (student_id, session_id)
    )

# -------------------------------
# 9️⃣ SHOW RESULTS
# -------------------------------
present = list(recognized_students)
absent = list(set(all_students) - recognized_students)

print("\n📘 Subject:", subject)
print("🟢 Present:", present)
print("🔴 Absent:", absent)

print("\n📊 Total Present:", len(present))
print("📊 Total Absent:", len(absent))

# -------------------------------
# SAVE & CLOSE
# -------------------------------
conn.commit()

cursor.close()
conn.close()

print("\n✅ Attendance stored successfully")