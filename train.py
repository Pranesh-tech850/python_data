
import pandas as pd
import random
import joblib

from itertools import combinations
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, confusion_matrix

from features import create_features


random.seed(42)


# 1. Load improved dataset
df = pd.read_csv("people_v3.csv")

print("Dataset loaded successfully!")
print("Total people:", len(df))


# 2. Split families into training and testing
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


# 3. Generate pairs from disconnected trees
def generate_pairs(people, negative_ratio=None):

    records = people.to_dict("records")

    positive_pairs = []
    negative_pairs = []

    for p1, p2 in combinations(records, 2):

        # Skip people from the same tree
        if p1["tree_id"] == p2["tree_id"]:
            continue

        # Generate ML features
        features = create_features(p1, p2)

        # Generate target label
        features["is_related"] = int(
            p1["family_id"] == p2["family_id"]
        )

        if features["is_related"] == 1:

            positive_pairs.append(features)

        else:

            negative_pairs.append(features)

    # Balance training dataset
    if negative_ratio is not None:

        negative_count = min(
            len(negative_pairs),
            len(positive_pairs) * negative_ratio
        )

        negative_pairs = random.sample(
            negative_pairs,
            negative_count
        )

    all_pairs = positive_pairs + negative_pairs

    random.shuffle(all_pairs)

    return pd.DataFrame(all_pairs)


# 4. Generate training and testing datasets
print("\nGenerating training pairs...")

train_df = generate_pairs(
    train_people,
    negative_ratio=2
)

print("Generating testing pairs...")

test_df = generate_pairs(test_people)


print("\nTraining pairs:", len(train_df))
print("Testing pairs:", len(test_df))

print("\nTraining label distribution:")
print(train_df["is_related"].value_counts())

print("\nTesting label distribution:")
print(test_df["is_related"].value_counts())


# 5. Separate features and target labels
X_train = train_df.drop(columns=["is_related"])

y_train = train_df["is_related"]

X_test = test_df.drop(columns=["is_related"])

y_test = test_df["is_related"]


print("\n===== MODEL FEATURES =====")

for column in X_train.columns:
    print(column)

print("\nTotal features:", X_train.shape[1])


# 6. Initialize Random Forest model
model = RandomForestClassifier(
    n_estimators=100,
    random_state=42,
    n_jobs=-1
)


# 7. Train model
print("\nTraining Random Forest Model V2...")

model.fit(X_train, y_train)

print("Model training completed!")


# 8. Test model
predictions = model.predict(X_test)


# 9. Evaluate model
print("\n===== CLASSIFICATION REPORT =====")

print(
    classification_report(
        y_test,
        predictions,
        zero_division=0
    )
)

print("\n===== CONFUSION MATRIX =====")

print(
    confusion_matrix(y_test, predictions)
)


# 10. Feature importance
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


# 11. Save training dataset
train_df.to_csv(
    "training_pairs_v2.csv",
    index=False
)


# 12. Save trained model
joblib.dump(
    model,
    "model_v2.pkl"
)

print("\nModel V2 saved successfully!")
