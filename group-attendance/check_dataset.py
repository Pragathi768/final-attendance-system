import pickle

with open("face_vectors.pkl", "rb") as f:
    data = pickle.load(f)

print("Names in dataset:")
print(data["names"])

print("\nTotal faces stored:", len(data["encodings"]))

print("\nExample face vector:")
print(data["encodings"][0][:10])   # first 10 numbers