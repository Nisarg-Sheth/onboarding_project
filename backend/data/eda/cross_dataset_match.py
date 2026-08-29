import pandas as pd
import re
import unicodedata


GLUCOFY_FILE = "nutrition_food_dataset.csv"
GI_REFERENCE_FILE = "gi_table_cleaned.csv"


def normalise_food_name(value):
    """
    Normalise food names for cross-dataset matching.

    Steps:
    - convert to lowercase
    - remove accents
    - replace '&' with 'and'
    - remove punctuation
    - collapse repeated whitespace
    """

    if pd.isna(value):
        return ""

    value = str(value).strip().lower()

    value = unicodedata.normalize("NFKD", value)
    value = "".join(
        c for c in value
        if not unicodedata.combining(c)
    )

    value = value.replace("&", " and ")

    value = re.sub(r"[^a-z0-9\s]", " ", value)
    value = re.sub(r"\s+", " ", value)

    return value.strip()


def main():

    # ---------------------------------------------------------
    # 1. LOAD DATASETS
    # ---------------------------------------------------------

    glucofy = pd.read_csv(GLUCOFY_FILE)
    gi_reference = pd.read_csv(GI_REFERENCE_FILE)

    print("=" * 70)
    print("CROSS-DATASET FOOD MATCHING")
    print("=" * 70)

    print("\nGLUCOFY DATASET")
    print(f"Rows: {len(glucofy)}")
    print(f"Columns: {len(glucofy.columns)}")

    print("\nGI REFERENCE DATASET")
    print(f"Rows: {len(gi_reference)}")
    print(f"Columns: {len(gi_reference.columns)}")


    # ---------------------------------------------------------
    # 2. CHECK REQUIRED COLUMNS
    # ---------------------------------------------------------

    if "name" not in glucofy.columns:
        raise ValueError(
            "Expected column 'name' was not found in Glucofy dataset."
        )

    if "food" not in gi_reference.columns:
        raise ValueError(
            "Expected column 'food' was not found in GI reference dataset."
        )


    # ---------------------------------------------------------
    # 3. PREPARE FOOD NAMES
    # ---------------------------------------------------------

    glucofy["raw_name"] = glucofy["name"].astype(str).str.strip()
    gi_reference["raw_name"] = (
        gi_reference["food"].astype(str).str.strip()
    )

    glucofy["normalised_name"] = (
        glucofy["raw_name"].apply(normalise_food_name)
    )

    gi_reference["normalised_name"] = (
        gi_reference["raw_name"].apply(normalise_food_name)
    )


    # ---------------------------------------------------------
    # 4. UNIQUE FOOD COUNTS
    # ---------------------------------------------------------

    glucofy_unique_raw = set(
        glucofy["raw_name"].dropna().str.lower()
    )

    gi_unique_raw = set(
        gi_reference["raw_name"].dropna().str.lower()
    )

    glucofy_unique_normalised = set(
        glucofy["normalised_name"]
    )

    gi_unique_normalised = set(
        gi_reference["normalised_name"]
    )

    glucofy_unique_normalised.discard("")
    gi_unique_normalised.discard("")

    print("\n" + "=" * 70)
    print("UNIQUE FOOD COVERAGE")
    print("=" * 70)

    print(
        f"Glucofy unique raw names: "
        f"{len(glucofy_unique_raw)}"
    )

    print(
        f"GI reference unique raw names: "
        f"{len(gi_unique_raw)}"
    )

    print(
        f"Glucofy unique normalised names: "
        f"{len(glucofy_unique_normalised)}"
    )

    print(
        f"GI reference unique normalised names: "
        f"{len(gi_unique_normalised)}"
    )


    # ---------------------------------------------------------
    # 5. EXACT RAW-NAME MATCHING
    # ---------------------------------------------------------

    exact_matches = (
        glucofy_unique_raw
        .intersection(gi_unique_raw)
    )

    exact_match_count = len(exact_matches)

    exact_match_rate = (
        exact_match_count /
        len(glucofy_unique_raw) * 100
        if glucofy_unique_raw
        else 0
    )


    # ---------------------------------------------------------
    # 6. NORMALISED MATCHING
    # ---------------------------------------------------------

    normalised_matches = (
        glucofy_unique_normalised
        .intersection(gi_unique_normalised)
    )

    normalised_match_count = len(normalised_matches)

    normalised_match_rate = (
        normalised_match_count /
        len(glucofy_unique_normalised) * 100
        if glucofy_unique_normalised
        else 0
    )

    additional_normalised_matches = (
        normalised_match_count -
        exact_match_count
    )


    # ---------------------------------------------------------
    # 7. UNMATCHED FOODS
    # ---------------------------------------------------------

    unmatched_names = (
        glucofy_unique_normalised -
        gi_unique_normalised
    )

    unmatched_count = len(unmatched_names)

    unmatched_rate = (
        unmatched_count /
        len(glucofy_unique_normalised) * 100
        if glucofy_unique_normalised
        else 0
    )


    # ---------------------------------------------------------
    # 8. PRINT MATCHING RESULTS
    # ---------------------------------------------------------

    print("\n" + "=" * 70)
    print("MATCHING RESULTS")
    print("=" * 70)

    print(
        f"Exact raw-name matches: "
        f"{exact_match_count}"
    )

    print(
        f"Exact raw-name match rate: "
        f"{exact_match_rate:.2f}%"
    )

    print(
        f"Normalised-name matches: "
        f"{normalised_match_count}"
    )

    print(
        f"Normalised-name match rate: "
        f"{normalised_match_rate:.2f}%"
    )

    print(
        f"Additional matches obtained through normalisation: "
        f"{additional_normalised_matches}"
    )

    print(
        f"Unmatched Glucofy foods after normalisation: "
        f"{unmatched_count}"
    )

    print(
        f"Unmatched rate after normalisation: "
        f"{unmatched_rate:.2f}%"
    )


    # ---------------------------------------------------------
    # 9. CREATE MATCH TABLE
    # ---------------------------------------------------------

    match_table = glucofy.merge(
        gi_reference[
            [
                "raw_name",
                "normalised_name",
                "gi",
                "ss",
                "gload",
                "food_category"
            ]
        ],
        on="normalised_name",
        how="left",
        suffixes=("_glucofy", "_gi_reference")
    )

    match_table["gi_reference_matched"] = (
        match_table["gi"].notna()
    )


    # ---------------------------------------------------------
    # 10. SAVE RESULTS
    # ---------------------------------------------------------

    match_table.to_csv(
        "cross_dataset_match_results.csv",
        index=False
    )

    unmatched_df = glucofy[
        ~glucofy["normalised_name"].isin(
            gi_unique_normalised
        )
    ].copy()

    unmatched_df.to_csv(
        "cross_dataset_unmatched_foods.csv",
        index=False
    )


    # ---------------------------------------------------------
    # 11. SAMPLE MATCHES
    # ---------------------------------------------------------

    matched_examples = match_table[
        match_table["gi_reference_matched"]
    ][
        [
            "raw_name_glucofy",
            "raw_name_gi_reference",
            "gi",
            "gload"
        ]
    ].head(20)

    print("\n" + "=" * 70)
    print("SAMPLE MATCHES")
    print("=" * 70)

    if len(matched_examples) > 0:
        print(
            matched_examples.to_string(
                index=False
            )
        )
    else:
        print(
            "No normalised matches were found."
        )


    # ---------------------------------------------------------
    # 12. SUMMARY
    # ---------------------------------------------------------

    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)

    print(
        f"Glucofy foods analysed: "
        f"{len(glucofy_unique_normalised)}"
    )

    print(
        f"GI reference foods: "
        f"{len(gi_unique_normalised)}"
    )

    print(
        f"Exact match coverage: "
        f"{exact_match_rate:.2f}%"
    )

    print(
        f"Normalised match coverage: "
        f"{normalised_match_rate:.2f}%"
    )

    print(
        f"Unmatched coverage: "
        f"{unmatched_rate:.2f}%"
    )

    print("\nFiles created:")

    print(
        "- cross_dataset_match_results.csv"
    )

    print(
        "- cross_dataset_unmatched_foods.csv"
    )


if __name__ == "__main__":
    main()
