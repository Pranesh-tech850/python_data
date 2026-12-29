import pandas as pd

from features_v3 import create_features

df = pd.read_csv("discovery_people_v3.csv")

p1 = df[df["person_id"] == "P1459"].iloc[0]

p2 = df[df["person_id"] == "P1452"].iloc[0]

features = create_features(p1, p2)

print("Person 1:", p1["name"])
print("Person 2:", p2["name"])

print("\n===== MODEL V3 FEATURES =====")

for key, value in features.items():

    print(f"{key}: {value:.4f}")

print("\nTotal features:", len(features))