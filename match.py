"""STEP 3 - Find the same person in different trees.
Run:  python match.py        ->  reads families.csv, creates matches.json"""
import json
import pandas as pd
from splink import DuckDBAPI, Linker

SHOW_FROM = 0.70      # below 70% is not suggested

people = pd.read_csv("families.csv", dtype={"father_id": str, "mother_id": str})
db = DuckDBAPI()
linker = Linker(people, "model.json", db)
pairs = linker.inference.predict().as_pandas_dataframe()
pairs = pairs.sort_values("match_probability", ascending=False)

about = people.set_index("person_id")


def text(pid):
    p = about.loc[pid]
    return f"{p['name']} (father {p['father_name']}, {p['village']}, {p['birth_year']}) in {p['tree_id']}"


print("\nSCORES (highest first)")
matches = []
for row in pairs.itertuples():
    a, b, score = row.person_id_l, row.person_id_r, row.match_probability
    ok = score >= SHOW_FROM
    print(f"{score * 100:6.2f}%  {'MATCH ' if ok else 'no    '} {text(a)}  <->  {text(b)}")
    if ok:
        matches.append({"personA": a, "personB": b, "score": min(round(score * 100, 1), 99.9)})  # never claim 100%

with open("matches.json", "w") as f:
    json.dump(matches, f, indent=2)
print(f"\n{len(matches)} match(es) saved in matches.json")
