
import pandas as pd
from rapidfuzz import fuzz


# 1. Fuzzy name similarity
def name_similarity(name1, name2):

    if pd.isna(name1) or pd.isna(name2):
        return 0.0

    return fuzz.ratio(
        str(name1).strip().lower(),
        str(name2).strip().lower()
    ) / 100.0


# 2. Birth year similarity
def year_similarity(year1, year2):

    if pd.isna(year1) or pd.isna(year2):
        return 0.0

    difference = abs(float(year1) - float(year2))

    return max(0.0, 1.0 - difference / 5.0)


# 3. Combined ancestor similarity
def ancestor_similarity(name1, year1, name2, year2):

    name_score = name_similarity(name1, name2)

    year_score = year_similarity(year1, year2)

    return name_score * year_score


# 4. Get ancestor details
def get_ancestors(person):

    return [
        (person["name"], person["birth_year"]),

        (
            person["father_name"],
            person["father_birth_year"]
        ),

        (
            person["grandfather_name"],
            person["grandfather_birth_year"]
        ),

        (
            person["great_grandfather_name"],
            person["great_grandfather_birth_year"]
        )
    ]


# 5. Check whether ancestor information is available
def available(record):

    name, year = record

    return int(
        pd.notna(name) and pd.notna(year)
    )


# 6. Create ML features
def create_features(p1, p2):

    ancestors1 = get_ancestors(p1)
    ancestors2 = get_ancestors(p2)

    features = {

        "age_difference": abs(
            p1["birth_year"] - p2["birth_year"]
        ),

        "same_surname": int(
            pd.notna(p1["surname"])
            and pd.notna(p2["surname"])
            and p1["surname"] == p2["surname"]
        ),

        "same_native_place": int(
            pd.notna(p1["native_place"])
            and pd.notna(p2["native_place"])
            and p1["native_place"] == p2["native_place"]
        )
    }

    # Compare ancestors across generations
    generation_names = [
        "self",
        "father",
        "grandfather",
        "great_grandfather"
    ]

    for i in range(4):

        for j in range(i, 4):

            if i == 0 and j == 0:
                continue

            name1, year1 = ancestors1[i]
            name2, year2 = ancestors2[j]

            reverse_name1, reverse_year1 = ancestors2[i]
            reverse_name2, reverse_year2 = ancestors1[j]

            feature_name = (
                generation_names[i]
                + "_"
                + generation_names[j]
            )

            score1 = ancestor_similarity(
                name1,
                year1,
                name2,
                year2
            )

            score2 = ancestor_similarity(
                reverse_name1,
                reverse_year1,
                reverse_name2,
                reverse_year2
            )

            features[feature_name + "_similarity"] = max(
                score1,
                score2
            )

            features[feature_name + "_available"] = max(
                available(ancestors1[i])
                * available(ancestors2[j]),

                available(ancestors2[i])
                * available(ancestors1[j])
            )

    return features
