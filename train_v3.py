
import pandas as pd
import random
import joblib

from itertools import combinations

from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    classification_report,
    confusion_matrix
)

from features_v3 import create_features


random.seed(42)


# 1. Load improved dataset
df = pd.read_csv("people_v4.csv")

print("Improved dataset loaded!")
print("Total people:", len(df))


# 2. Split families into train and test
family_ids = df["family_id"].unique()

train_families, test_families = train_test_split(
    family_ids,
    test_size=0.2,
    random_state=42
)

train_people = df[
    df["family_id"].isin(train_families)
]

test_people = df[
    df["family_id"].isin(test_families)
]

print("Training families:", len(train_families))
print("Testing families:", len(test_families))


# 3. Generate training and testing pairs
def generate_pairs(people, training=False):

    records = people.to_dict("records")

    positive_pairs = []
    hard_negatives = []
    easy_negatives = []

    for p1, p2 in combinations(records, 2):

        # Only disconnected family trees
        if p1["tree_id"] == p2["tree_id"]:
            continue

        is_related = int(
            p1["family_id"] == p2["family_id"]
        )

        if is_related == 1:

            positive_pairs.append((p1, p2, 1))

        else:

            same_surname = (
                p1["surname"] == p2["surname"]
            )

            same_place = (
                p1["native_place"] == p2["native_place"]
            )

            if same_surname and same_place:

                hard_negatives.append((p1, p2, 0))

            else:

                easy_negatives.append((p1, p2, 0))


    print("Positive pairs:", len(positive_pairs))
    print("Available hard negatives:", len(hard_negatives))
    print("Available easy negatives:", len(easy_negatives))


    # 4. Sample negative pairs before feature extraction
    if training:

        hard_count = min(
            len(hard_negatives),
            len(positive_pairs) * 2
        )

        easy_count = min(
            len(easy_negatives),
            len(positive_pairs)
        )

        hard_negatives = random.sample(
            hard_negatives,
            hard_count
        )

        easy_negatives = random.sample(
            easy_negatives,
            easy_count
        )


    all_pairs = (
        positive_pairs
        + hard_negatives
        + easy_negatives
    )

    random.shuffle(all_pairs)


    # 5. Extract all 21 features
    feature_records = []

    for p1, p2, label in all_pairs:

        features = create_features(p1, p2)

        features["is_related"] = label

        feature_records.append(features)

    return pd.DataFrame(feature_records)


print("\n===== GENERATING TRAINING PAIRS =====")

train_df = generate_pairs(
    train_people,
    training=True
)


print("\n===== GENERATING TESTING PAIRS =====")

test_df = generate_pairs(
    test_people,
    training=False
)


print("\nTraining pairs:", len(train_df))
print("Testing pairs:", len(test_df))


# 6. Separate features and labels
X_train = train_df.drop(columns=["is_related"])
y_train = train_df["is_related"]

X_test = test_df.drop(columns=["is_related"])
y_test = test_df["is_related"]

print("\nTotal features:", X_train.shape[1])

print("\nTraining label distribution:")
print(y_train.value_counts())

print("\nTesting label distribution:")
print(y_test.value_counts())


# 7. Train Random Forest Model V3
model = RandomForestClassifier(
    n_estimators=200,
    random_state=42,
    n_jobs=-1,
    min_samples_leaf=3
)

print("\nTraining Random Forest Model V3...")

model.fit(X_train, y_train)

print("Model V3 training completed!")


# 8. Evaluate model
predictions = model.predict(X_test)

print("\n===== CLASSIFICATION REPORT =====")

print(
    classification_report(
        y_test,
        predictions,
        zero_division=0
    )
)

print("\n===== CONFUSION MATRIX =====")

print(confusion_matrix(y_test, predictions))


# 9. Feature importance
importance_df = pd.DataFrame({

    "feature": X_train.columns,

    "importance": model.feature_importances_
})

importance_df = importance_df.sort_values(
    by="importance",
    ascending=False
)

print("\n===== FEATURE IMPORTANCE =====")

print(importance_df.to_string(index=False))


# 10. Save model and training pairs
joblib.dump(model, "model_v3.pkl")

train_df.to_csv(
    "training_pairs_v3.csv",
    index=False
)

print("\nModel V3 saved successfully!")
