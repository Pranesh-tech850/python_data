
import pandas as pd
import joblib

from features import create_features
from relationship import discover_relationship


# 1. Load dataset and Model V2
df = pd.read_csv("discovery_people.csv")

model = joblib.load("model_v2.pkl")

print("Dataset loaded successfully!")
print("Model V2 loaded successfully!")


# 2. Get username
username = input("Enter username: ").strip()

matched_people = df[
    df["name"].str.lower() == username.lower()
]

if matched_people.empty:
    print("User not found!")
    exit()


# 3. Select current user
if len(matched_people) == 1:

    current_user = matched_people.iloc[0]

else:

    print(matched_people[[
        "person_id",
        "name",
        "birth_year",
        "tree_id"
    ]].to_string(index=False))

    person_id = input(
        "Enter your person ID: "
    ).strip().upper()

    selected = matched_people[
        matched_people["person_id"] == person_id
    ]

    if selected.empty:
        print("Invalid person ID!")
        exit()

    current_user = selected.iloc[0]


print("\n========================================")
print(f"{current_user['name']} logs in")
print("========================================")

print("Current Tree:", current_user["tree_id"])


# 4. Select candidates from disconnected trees
candidates = df[
    (df["person_id"] != current_user["person_id"])
    &
    (df["tree_id"] != current_user["tree_id"])
].copy()


if candidates.empty:
    print("No candidates available!")
    exit()


# 5. Generate all 10 features using features.py
feature_list = []

for index, person in candidates.iterrows():

    features = create_features(
        current_user,
        person
    )

    feature_list.append(features)


feature_df = pd.DataFrame(feature_list)

print("Total comparisons:", len(feature_df))

print("Total features:", feature_df.shape[1])


# 6. Validate model features
expected_features = list(model.feature_names_in_)

missing_features = [
    feature
    for feature in expected_features
    if feature not in feature_df.columns
]

if missing_features:

    print("Missing features:", missing_features)

    exit()


# Maintain the same feature order used during training
feature_df = feature_df[expected_features]

print("\n===== PREDICTION FEATURES =====")

for column in feature_df.columns:
    print(column)


# 7. Generate ML predictions
probabilities = model.predict_proba(feature_df)

candidates["model_score"] = probabilities[:, 1]


# 8. Filter potential relatives
THRESHOLD = 0.80

suggestions = candidates[
    candidates["model_score"] >= THRESHOLD
].copy()


# 9. Discover relationship paths
results = []

for index, person in suggestions.iterrows():

    relationship = discover_relationship(
        current_user,
        person
    )

    results.append({

        "person_id": person["person_id"],

        "name": person["name"],

        "tree_id": person["tree_id"],

        "model_score": person["model_score"],

        "relationship": relationship["relationship"],

        "path": relationship["path"],

        "persons": relationship["persons"],

        "depth": relationship["depth"],

        "explanation": relationship["explanation"]
    })


# 10. Sort suggestions
results.sort(

    key=lambda person: (
        person["relationship"] != "Unknown",
        person["model_score"]
    ),

    reverse=True
)


# 11. Display automatic suggestions
print("\n===== AUTOMATIC RELATIVE SUGGESTIONS =====")

print("Total suggestions:", len(results))


if not results:

    print("No potential relatives found.")

else:

    for person in results[:10]:

        print(f"\nName: {person['name']}")

        print(f"Person ID: {person['person_id']}")

        print(f"Tree ID: {person['tree_id']}")

        if person["relationship"] == "Unknown":

            print("Relationship: Potential relative")

        else:

            print(
                f"Relationship: Might be your "
                f"{person['relationship'].lower()}"
            )

        print(
            f"Model Score: "
            f"{person['model_score'] * 100:.2f}%"
        )

        print(f"Possible Path: {person['path']}")

        print(f"Persons: {person['persons']}")

        depth = person["depth"]

        print(
            f"Depth: "
            f"{depth if depth is not None else 'Unknown'}"
        )

        print("\nRelationship Explanation:")

        print(person["explanation"])

        print("\nStatus: Unverified")

        print("-" * 50)
