import os
import numpy as np
import psycopg2
from deepface import DeepFace

dataset_path = "dataset"

# Connect to PostgreSQL
conn = psycopg2.connect(
    host="localhost",
    database="smart_attendance",
    user="postgres",
    password="Hirani@2006"
)

cursor = conn.cursor()

for person in os.listdir(dataset_path):

    person_folder = os.path.join(dataset_path, person)

    person_vectors = []

    for img_name in os.listdir(person_folder):

        img_path = os.path.join(person_folder, img_name)

        try:
            embedding = DeepFace.represent(
                img_path=img_path,
                model_name="Facenet",
                enforce_detection=False
            )

            vector = embedding[0]["embedding"]
            person_vectors.append(vector)

        except:
            print("Face not detected:", img_name)

    # Calculate average vector
    if len(person_vectors) > 0:

        avg_vector = np.mean(person_vectors, axis=0)

        # Get student ID
        cursor.execute(
            "SELECT id FROM students WHERE id=%s",
            (person,)
        )

        result = cursor.fetchone()

        if result:

            student_id = result[0]

            # Remove old embedding if exists
            cursor.execute(
                "DELETE FROM face_embeddings WHERE student_id=%s",
                (student_id,)
            )

            # Insert new embedding
            cursor.execute(
                """
                INSERT INTO face_embeddings (student_id, embedding)
                VALUES (%s, %s)
                """,
                (student_id, avg_vector.tolist())
            )

            conn.commit()

            print(f"{person}: embedding stored")

        else:
            print(f"{person} not found in students table")

cursor.close()
conn.close()

print("All embeddings stored successfully")