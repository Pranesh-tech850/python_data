
import random
import pandas as pd

random.seed(42)

TOTAL_PEOPLE = 2000
MEMBERS_PER_FAMILY = 10

FIRST_NAMES = [
    "Praneshwar", "Kumar", "Aswin", "Sanjay",
    "Balaji", "Ravi", "Suresh", "Arun",
    "Ajith", "Guru", "Ramesh", "Vijay"
]

SURNAMES = [
    "Raman", "Krishnan", "Murugan",
    "Selvam", "Subramani", "Nathan"
]

CITIES = [
    "Madurai", "Chennai", "Coimbatore",
    "Salem", "Trichy", "Dindigul",
    "Erode", "Karur"
]

MOTHER_TONGUES = [
    "Tamil", "Sourashtra", "Telugu",
    "Malayalam", "Kannada", "Hindi"
]

PARENT_MAP = {
    0: None,
    1: 0,
    2: 0,
    3: 1,
    4: 1,
    5: 2,
    6: 2,
    7: 3,
    8: 5,
    9: 6
}

BRANCH_MAP = {
    0: 0,
    1: 1,
    2: 2,
    3: 1,
    4: 1,
    5: 2,
    6: 2,
    7: 1,
    8: 2,
    9: 2
}

people = []
families = {}


# 1. Generate people
for i in range(TOTAL_PEOPLE):

    family_number = i // MEMBERS_PER_FAMILY + 1

    family_id = f"F{family_number:04d}"

    member_position = i % MEMBERS_PER_FAMILY

    family_start = i - member_position

    father_position = PARENT_MAP[member_position]

    if father_position is None:

        father_id = None

        birth_year = random.randint(1935, 1950)

    else:

        father_index = family_start + father_position

        father_id = f"P{father_index + 1:04d}"

        father_birth_year = people[father_index]["birth_year"]

        birth_year = father_birth_year + random.randint(20, 25)

    if family_id not in families:

        families[family_id] = {
            "surname": random.choice(SURNAMES),
            "native_place": random.choice(CITIES),
            "mother_tongue": random.choice(MOTHER_TONGUES)
        }

    person = {
        "person_id": f"P{i+1:04d}",
        "name": random.choice(FIRST_NAMES),
        "surname": families[family_id]["surname"],
        "native_place": families[family_id]["native_place"],
        "birth_year": birth_year,
        "nationality": "Indian",
        "mother_tongue": families[family_id]["mother_tongue"],
        "family_id": family_id,
        "father_id": father_id
    }

    people.append(person)


# 2. Create person lookup dictionary
person_lookup = {
    person["person_id"]: person
    for person in people
}


# 3. Add ancestor information
for person in people:

    person["father_name"] = None
    person["father_birth_year"] = None

    person["grandfather_name"] = None
    person["grandfather_birth_year"] = None

    father = person_lookup.get(person["father_id"])

    if father is not None:

        person["father_name"] = father["name"]

        person["father_birth_year"] = father["birth_year"]

        grandfather = person_lookup.get(
            father["father_id"]
        )

        if grandfather is not None:

            person["grandfather_name"] = grandfather["name"]

            person["grandfather_birth_year"] = grandfather["birth_year"]


# 4. Assign disconnected tree IDs
for i, person in enumerate(people):

    family_number = i // MEMBERS_PER_FAMILY

    member_position = i % MEMBERS_PER_FAMILY

    branch = BRANCH_MAP[member_position]

    tree_number = family_number * 3 + branch

    person["tree_id"] = f"T{tree_number:04d}"


# 5. Store visible relationships
for person in people:

    father = person_lookup.get(person["father_id"])

    person["visible_father_id"] = None

    if father is not None:

        if father["tree_id"] == person["tree_id"]:

            person["visible_father_id"] = father["person_id"]


# 6. Convert into DataFrame
df = pd.DataFrame(people)


# 7. Display dataset details
print("Total people:", len(df))

print("Total families:", df["family_id"].nunique())

print("Total trees:", df["tree_id"].nunique())

print("\n===== DISCONNECTED FAMILY TREES =====")

print(df[[
    "person_id",
    "name",
    "birth_year",
    "father_name",
    "grandfather_name",
    "tree_id",
    "visible_father_id"
]].head(10).to_string(index=False))

print("\nDataset shape:", df.shape)


# 8. Save training dataset with hidden labels
df.to_csv("people_v3.csv", index=False)


# 9. Create separate prediction dataset
prediction_df = df.drop(
    columns=["family_id", "father_id", "mother_tongue"]
)

prediction_df.to_csv(
    "discovery_people.csv",
    index=False
)

print("\nDisconnected family trees generated successfully!")

print("Training dataset: people_v3.csv")

print("Prediction dataset: discovery_people.csv")
