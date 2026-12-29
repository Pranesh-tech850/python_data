import pandas as pd
from features import create_features

df = pd.read_csv("discovery_people.csv")

p1 = df[df["person_id"] == "P0006"].iloc[0]

p2 = df[df["person_id"] == "P0002"].iloc[0]

features = create_features(p1, p2)

for key, value in features.items():
    print(key, ":", value)