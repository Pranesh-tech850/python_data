import pandas as pd


def match_name(value1, value2):

    if pd.isna(value1) or pd.isna(value2):
        return 0

    return int(
        str(value1).strip().lower()
        == str(value2).strip().lower()
    )


def match_year(value1, value2):

    if pd.isna(value1) or pd.isna(value2):
        return 0

    return int(value1 == value2)


def create_features(p1, p2):

    return {

        "age_difference": abs(
            p1["birth_year"] - p2["birth_year"]
        ),

        "same_surname": match_name(
            p1["surname"], p2["surname"]
        ),

        "same_native_place": match_name(
            p1["native_place"], p2["native_place"]
        ),

        "same_father_name": match_name(
            p1["father_name"], p2["father_name"]
        ),

        "same_father_birth_year": match_year(
            p1["father_birth_year"],
            p2["father_birth_year"]
        ),

        "same_grandfather_name": match_name(
            p1["grandfather_name"],
            p2["grandfather_name"]
        ),

        "same_grandfather_birth_year": match_year(
            p1["grandfather_birth_year"],
            p2["grandfather_birth_year"]
        ),

        "parent_child_match": max(

            match_name(p1["name"], p2["father_name"])
            * match_year(
                p1["birth_year"],
                p2["father_birth_year"]
            ),

            match_name(p2["name"], p1["father_name"])
            * match_year(
                p2["birth_year"],
                p1["father_birth_year"]
            )
        ),

        "grandparent_match": max(

            match_name(
                p1["name"], p2["grandfather_name"]
            )
            * match_year(
                p1["birth_year"],
                p2["grandfather_birth_year"]
            ),

            match_name(
                p2["name"], p1["grandfather_name"]
            )
            * match_year(
                p2["birth_year"],
                p1["grandfather_birth_year"]
            )
        ),

        "cross_generation_match": max(

            match_name(
                p1["father_name"],
                p2["grandfather_name"]
            )
            * match_year(
                p1["father_birth_year"],
                p2["grandfather_birth_year"]
            ),

            match_name(
                p2["father_name"],
                p1["grandfather_name"]
            )
            * match_year(
                p2["father_birth_year"],
                p1["grandfather_birth_year"]
            )
        )
    }