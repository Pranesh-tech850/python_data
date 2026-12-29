
import pandas as pd


# 1. Check whether two person records match
def same_person(name1, year1, name2, year2):

    values = [name1, year1, name2, year2]

    if any(pd.isna(value) for value in values):
        return False

    same_name = (
        str(name1).strip().lower()
        == str(name2).strip().lower()
    )

    same_year = int(year1) == int(year2)

    return same_name and same_year


# 2. Discover possible relationship
def discover_relationship(user, candidate):

    user_name = user["name"]
    candidate_name = candidate["name"]

    # Prevent self comparison
    if user["person_id"] == candidate["person_id"]:

        return {
            "relationship": "Self",
            "path": "Self",
            "persons": user_name,
            "depth": 0,
            "explanation": "Both records represent the same person."
        }


    # 3. Possible father
    if same_person(
        user["father_name"],
        user["father_birth_year"],
        candidate["name"],
        candidate["birth_year"]
    ):

        return {
            "relationship": "Father",
            "path": "father",
            "persons": f"{user_name} -> {candidate_name}",
            "depth": 1,
            "explanation": (
                f"{candidate_name} matches "
                f"{user_name}'s recorded father details."
            )
        }


    # 4. Possible son
    if same_person(
        candidate["father_name"],
        candidate["father_birth_year"],
        user["name"],
        user["birth_year"]
    ):

        return {
            "relationship": "Son",
            "path": "son",
            "persons": f"{user_name} -> {candidate_name}",
            "depth": 1,
            "explanation": (
                f"{user_name} matches "
                f"{candidate_name}'s recorded father details."
            )
        }


    # 5. Possible grandfather
    if same_person(
        user["grandfather_name"],
        user["grandfather_birth_year"],
        candidate["name"],
        candidate["birth_year"]
    ):

        father = user["father_name"]

        return {
            "relationship": "Grandfather",
            "path": "father -> father",
            "persons": (
                f"{user_name} -> {father} -> {candidate_name}"
            ),
            "depth": 2,
            "explanation": (
                f"{candidate_name} matches "
                f"{user_name}'s recorded grandfather details."
            )
        }


    # 6. Possible grandson
    if same_person(
        candidate["grandfather_name"],
        candidate["grandfather_birth_year"],
        user["name"],
        user["birth_year"]
    ):

        candidate_father = candidate["father_name"]

        return {
            "relationship": "Grandson",
            "path": "son -> son",
            "persons": (
                f"{user_name} -> "
                f"{candidate_father} -> {candidate_name}"
            ),
            "depth": 2,
            "explanation": (
                f"{user_name} matches "
                f"{candidate_name}'s recorded grandfather details."
            )
        }


    # 7. Possible brother
    if same_person(
        user["father_name"],
        user["father_birth_year"],
        candidate["father_name"],
        candidate["father_birth_year"]
    ):

        father = user["father_name"]

        return {
            "relationship": "Brother",
            "path": "father -> son",
            "persons": (
                f"{user_name} -> {father} -> {candidate_name}"
            ),
            "depth": 2,
            "explanation": (
                f"{user_name} and {candidate_name} "
                f"have matching father details: {father}."
            )
        }


    # 8. Possible uncle
    if same_person(
        user["grandfather_name"],
        user["grandfather_birth_year"],
        candidate["father_name"],
        candidate["father_birth_year"]
    ):

        father = user["father_name"]
        grandfather = user["grandfather_name"]

        if not same_person(
            father,
            user["father_birth_year"],
            candidate["name"],
            candidate["birth_year"]
        ):

            return {
                "relationship": "Uncle",
                "path": "father -> father -> son",
                "persons": (
                    f"{user_name} -> {father} -> "
                    f"{grandfather} -> {candidate_name}"
                ),
                "depth": 3,
                "explanation": (
                    f"{candidate_name} may be a brother "
                    f"of {user_name}'s father, {father}."
                )
            }


    # 9. Possible nephew
    if same_person(
        user["father_name"],
        user["father_birth_year"],
        candidate["grandfather_name"],
        candidate["grandfather_birth_year"]
    ):

        father = user["father_name"]
        candidate_father = candidate["father_name"]

        if not same_person(
            user["name"],
            user["birth_year"],
            candidate["father_name"],
            candidate["father_birth_year"]
        ):

            return {
                "relationship": "Nephew",
                "path": "father -> son -> son",
                "persons": (
                    f"{user_name} -> {father} -> "
                    f"{candidate_father} -> {candidate_name}"
                ),
                "depth": 3,
                "explanation": (
                    f"{candidate_name} may be the son "
                    f"of {user_name}'s brother."
                )
            }


    # 10. Possible first cousin
    if same_person(
        user["grandfather_name"],
        user["grandfather_birth_year"],
        candidate["grandfather_name"],
        candidate["grandfather_birth_year"]
    ):

        father_values = [
            user["father_name"],
            user["father_birth_year"],
            candidate["father_name"],
            candidate["father_birth_year"]
        ]

        if not any(pd.isna(v) for v in father_values):

            if not same_person(
                user["father_name"],
                user["father_birth_year"],
                candidate["father_name"],
                candidate["father_birth_year"]
            ):

                return {
                    "relationship": "First Cousin",
                    "path": "father -> father -> son -> son",
                    "persons": (
                        f"{user_name} -> "
                        f"{user['father_name']} -> "
                        f"{user['grandfather_name']} -> "
                        f"{candidate['father_name']} -> "
                        f"{candidate_name}"
                    ),
                    "depth": 4,
                    "explanation": (
                        f"{user_name} and {candidate_name} "
                        "have matching grandfather details "
                        "but different recorded fathers."
                    )
                }


    # 11. Insufficient relationship evidence
    return {
        "relationship": "Unknown",
        "path": "Unknown",
        "persons": f"{user_name} -> ? -> {candidate_name}",
        "depth": None,
        "explanation": (
            "Insufficient evidence to infer a relationship path."
        )
    }
