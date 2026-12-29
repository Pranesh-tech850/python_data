"""STEP 1 - Make random people for training. All names are made up.
Run:  python make_data.py    ->  creates training_people.csv

real_person is the correct answer (same number = same person).
Splink never sees it. train.py uses it only at the end, to check accuracy."""
import random
import pandas as pd

random.seed(7)      # change or remove this number to get different random people

STARTS = ["Mur", "Sel", "Kum", "Raj", "Gan", "Vel", "Sub", "Pal", "Kan", "Moh",
          "Sar", "Nat", "Man", "Sek", "Dur", "Ela", "Tham", "Ari", "Bala", "Chin"]
ENDS = ["ugan", "vam", "aran", "endran", "esan", "avan", "athan", "ivel", "usamy", "appan", "araj", "inathan"]
NAMES = [a + b for a in STARTS for b in ENDS]
VILLAGES = ["Madurai", "Theni", "Salem", "Erode", "Karur", "Trichy", "Dindigul", "Tenkasi",
            "Sivakasi", "Palani", "Ooty", "Vellore", "Ariyalur", "Namakkal", "Pollachi"]


def new_person():
    return {"name": random.choice(NAMES), "father_name": random.choice(NAMES),
            "village": random.choice(VILLAGES), "birth_year": random.randint(1925, 2005)}


def spelling_mistake(text):
    i = random.randrange(1, len(text) - 1)
    return text[:i] + text[i] + text[i:]          # Murugan -> Murrugan


def typed_by_another_relative(person):
    """The same person, entered in another tree with small differences."""
    p = dict(person)
    if random.random() < 0.20: p["name"] = spelling_mistake(p["name"])
    if random.random() < 0.20: p["father_name"] = spelling_mistake(p["father_name"])
    if random.random() < 0.10: p["village"] = random.choice(VILLAGES)
    if random.random() < 0.25: p["birth_year"] += random.choice([-2, -1, 1, 2])
    return p


def make_people(count=2000, repeated=500, brothers=300):
    people = [{**new_person(), "real_person": i} for i in range(count)]
    # brothers: same father and village, but a different name (NOT the same person)
    for p in people[:brothers]:
        people.append({**p, "name": random.choice(NAMES), "real_person": len(people),
                       "birth_year": p["birth_year"] + random.randint(2, 8)})
    # the same person added again in another family's tree
    people += [typed_by_another_relative(p) for p in people[:repeated]]
    random.shuffle(people)
    return pd.DataFrame([{"person_id": f"p{i}", "tree_id": f"t{i}", **p} for i, p in enumerate(people)])


if __name__ == "__main__":
    data = make_people()
    data.to_csv("training_people.csv", index=False)
    print(data.head(8).to_string(index=False))
    print(f"\n{len(data)} random people saved in training_people.csv")
