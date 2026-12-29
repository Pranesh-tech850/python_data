import pandas as pd

from relationship_v3 import discover_relationship

df = pd.read_csv("discovery_people_v3.csv")

user = df[df["person_id"] == "P1459"].iloc[0]

candidate = df[df["person_id"] == "P1452"].iloc[0]

result = discover_relationship(user, candidate)

print("\n===== RELATIONSHIP DISCOVERY =====")

print("User:", user["name"])

print("Candidate:", candidate["name"])

print("Relationship:", result["relationship"])

print("Path:", result["path"])

print("Persons:", result["persons"])

print("Depth:", result["depth"])

print("\nRelationship Explanation:")

print(result["explanation"])

print("\nStatus: Unverified")