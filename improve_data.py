
import pandas as pd
import random

random.seed(42)


# 1. Load existing dataset
df = pd.read_csv("people_v3.csv")

print("Original dataset loaded!")
print("Total people:", len(df))


SURNAMES = [
    "Raman", "Krishnan", "Murugan",
    "Selvam", "Subramani", "Nathan"
]

CITIES = [
    "Madurai", "Chennai", "Coimbatore",
    "Salem", "Trichy", "Dindigul",
    "Erode", "Karur"
]


# 2. Create lookup using original records
person_lookup = df.set_index(
    "person_id"
).to_dict("index")


# 3. Add great-grandfather information
df["great_grandfather_name"] = None

df["great_grandfather_birth_year"] = float("nan")


for index, person in df.iterrows():

    father = person_lookup.get(
        person["father_id"]
    )

    if father is None:
        continue

    grandfather = person_lookup.get(
        father["father_id"]
    )

    if grandfather is None:
        continue

    great_grandfather = person_lookup.get(
        grandfather["father_id"]
    )

    if great_grandfather is None:
        continue

    df.at[index, "great_grandfather_name"] = (
        great_grandfather["name"]
    )

    df.at[index, "great_grandfather_birth_year"] = (
        great_grandfather["birth_year"]
    )


# 4. Introduce spelling variations
def change_spelling(name):

    if pd.isna(name):
        return name

    variations = {
        "Praneshwar": "Praneshvar",
        "Kumar": "Kumaar",
        "Ajith": "Ajit",
        "Suresh": "Sures",
        "Ramesh": "Rames",
        "Balaji": "Balaaji",
        "Aswin": "Ashwin",
        "Sanjay": "Sanjai",
        "Guru": "Guroo",
        "Arun": "Arunn",
        "Vijay": "Vijai",
        "Ravi": "Ravee"
    }

    return variations.get(name, name)


# 5. Introduce realistic data variations
surname_changes = 0
place_changes = 0
spelling_changes = 0
year_changes = 0
missing_records = 0


ancestor_fields = [
    ("father_name", "father_birth_year"),
    ("grandfather_name", "grandfather_birth_year"),
    (
        "great_grandfather_name",
        "great_grandfather_birth_year"
    )
]


for index, person in df.iterrows():

    # 15% surname variation
    if random.random() < 0.15:

        alternatives = [
            surname for surname in SURNAMES
            if surname != person["surname"]
        ]

        df.at[index, "surname"] = random.choice(
            alternatives
        )

        surname_changes += 1


    # 25% native place variation
    if random.random() < 0.25:

        alternatives = [
            city for city in CITIES
            if city != person["native_place"]
        ]

        df.at[index, "native_place"] = random.choice(
            alternatives
        )

        place_changes += 1


    # Introduce variations in recorded ancestor details
    for name_column, year_column in ancestor_fields:

        if pd.isna(person[name_column]):
            continue


        # 10% missing ancestor records
        if random.random() < 0.10:

            df.at[index, name_column] = None

            df.at[index, year_column] = float("nan")

            missing_records += 1

            continue


        # 10% spelling variation
        if random.random() < 0.10:

            original_name = person[name_column]

            modified_name = change_spelling(
                original_name
            )

            df.at[index, name_column] = modified_name

            if original_name != modified_name:

                spelling_changes += 1


        # 10% birth year recording variation
        if random.random() < 0.10:

            if not pd.isna(person[year_column]):

                df.at[index, year_column] = (
                    person[year_column]
                    + random.choice([-2, -1, 1, 2])
                )

                year_changes += 1


# 6. Save improved training dataset
df.to_csv(
    "people_v4.csv",
    index=False
)


# 7. Create prediction dataset without hidden labels
discovery_df = df.drop(
    columns=[
        "family_id",
        "father_id",
        "mother_tongue"
    ]
)

discovery_df.to_csv(
    "discovery_people_v3.csv",
    index=False
)


# 8. Display dataset statistics
print("\n===== IMPROVED DATASET =====")

print("Total people:", len(df))

print("Total families:", df["family_id"].nunique())

print("Total trees:", df["tree_id"].nunique())

print("Surname changes:", surname_changes)

print("Native place changes:", place_changes)

print("Spelling changes:", spelling_changes)

print("Birth year changes:", year_changes)

print("Missing ancestor records:", missing_records)

print("Dataset shape:", df.shape)


print("\n===== SAMPLE RECORDS =====")

print(df[[
    "person_id",
    "name",
    "surname",
    "native_place",
    "father_name",
    "grandfather_name",
    "great_grandfather_name"
]].head(10).to_string(index=False))


print("\nImproved dataset generated successfully!")

print("Training dataset: people_v4.csv")

print("Prediction dataset: discovery_people_v3.csv")
