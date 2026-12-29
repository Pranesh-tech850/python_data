"""STEP 2 - Train Splink on training_people.csv and save the model.
Run:  python train.py        ->  creates model.json

No correct answers are given to Splink. It learns from the records alone
(unsupervised learning)."""
import pandas as pd
import splink.comparison_level_library as cll
import splink.comparison_library as cl
from splink import DuckDBAPI, Linker, SettingsCreator, block_on

# ---------- 1. What Splink compares ----------
birth_year = cl.CustomComparison(
    output_column_name="birth_year",
    comparison_levels=[
        cll.NullLevel("birth_year"),
        cll.ExactMatchLevel("birth_year"),
        cll.CustomLevel("abs(birth_year_l - birth_year_r) <= 2", "within 2 years"),
        cll.ElseLevel(),
    ],
)


def different_trees(column):
    return f"l.{column} = r.{column} and l.tree_id <> r.tree_id"


settings = SettingsCreator(
    link_type="dedupe_only",
    unique_id_column_name="person_id",
    comparisons=[
        cl.JaroWinklerAtThresholds("name", [0.9]),
        cl.JaroWinklerAtThresholds("father_name", [0.9]),
        cl.ExactMatch("village"),
        birth_year,
    ],
    # only these pairs are compared, to save time
    blocking_rules_to_generate_predictions=[different_trees("village"), different_trees("name")],
    additional_columns_to_retain=["tree_id"],
)

# ---------- 2. Train ----------
if __name__ == "__main__":
    data = pd.read_csv("training_people.csv")
    db = DuckDBAPI()
    # the answer column is removed before Splink gets the data
    linker = Linker(data.drop(columns="real_person"), settings, db)
    linker.training.estimate_probability_two_random_records_match(
        [block_on("name", "father_name", "village")], recall=0.55)
    linker.training.estimate_u_using_random_sampling(max_pairs=2e6)
    linker.training.estimate_parameters_using_expectation_maximisation(block_on("name", "village"))
    linker.training.estimate_parameters_using_expectation_maximisation(block_on("father_name", "birth_year"))
    linker.misc.save_model_to_json("model.json", overwrite=True)
    print("\nTraining finished. Model saved in model.json")

    # ---------- 3. Check: how many did it get right? ----------
    answer = data.set_index("person_id")["real_person"]
    real = int((data["real_person"].value_counts() == 2).sum())
    found = linker.inference.predict(threshold_match_probability=0.7).as_pandas_dataframe()
    correct = int((found.person_id_l.map(answer) == found.person_id_r.map(answer)).sum())
    print("\nACCURACY CHECK (score 70% or more)")
    print(f"  Real matches in the data : {real}")
    print(f"  Splink suggested         : {len(found)}")
    print(f"  Correct                  : {correct}")
    print(f"  Wrong                    : {len(found) - correct}")
    print(f"  Missed                   : {real - correct}")
