import pandas as pd
import re
import unicodedata
from rapidfuzz import process, fuzz


GLUCOFY_FILE = "nutrition_food_dataset.csv"
GI_REFERENCE_FILE = "gi_table_cleaned.csv"

OUTPUT_FILE = "fuzzy_match_candidates.csv"
SUMMARY_FILE = "fuzzy_match_summary.txt"


def normalise_food_name(value):
    """
    Normalise food names before matching.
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
    # 1. LOAD DATA
    # ---------------------------------------------------------

    glucofy = pd.read_csv(GLUCOFY_FILE)
    gi_reference = pd.read_csv(GI_REFERENCE_FILE)

    if "name" not in glucofy.columns:
        raise ValueError(
            "Column 'name' not found in Glucofy dataset."
        )

    if "food" not in gi_reference.columns:
        raise ValueError(
            "Column 'food' not found in GI reference dataset."
        )


    # ---------------------------------------------------------
    # 2. NORMALISE FOOD NAMES
    # ---------------------------------------------------------

    glucofy["normalised_name"] = (
        glucofy["name"]
        .apply(normalise_food_name)
    )

    gi_reference["normalised_name"] = (
        gi_reference["food"]
        .apply(normalise_food_name)
    )


    # ---------------------------------------------------------
    # 3. REMOVE EMPTY NAMES
    # ---------------------------------------------------------

    glucofy = glucofy[
        glucofy["normalised_name"] != ""
    ].copy()

    gi_reference = gi_reference[
        gi_reference["normalised_name"] != ""
    ].copy()


    # ---------------------------------------------------------
    # 4. IDENTIFY FOODS ALREADY MATCHED BY NORMALISATION
    # ---------------------------------------------------------

    gi_name_set = set(
        gi_reference["normalised_name"]
    )

    already_matched = glucofy[
        glucofy["normalised_name"].isin(
            gi_name_set
        )
    ]

    unmatched = glucofy[
        ~glucofy["normalised_name"].isin(
            gi_name_set
        )
    ].copy()


    # Use unique normalised names for fuzzy analysis
    unmatched_unique = (
        unmatched[
            [
                "name",
                "category",
                "normalised_name"
            ]
        ]
        .drop_duplicates(
            subset=["normalised_name"]
        )
        .reset_index(drop=True)
    )

    gi_unique = (
        gi_reference[
            [
                "food",
                "food_category",
                "gi",
                "gload",
                "normalised_name"
            ]
        ]
        .drop_duplicates(
            subset=["normalised_name"]
        )
        .reset_index(drop=True)
    )


    # ---------------------------------------------------------
    # 5. PREPARE GI REFERENCE LOOKUP
    # ---------------------------------------------------------

    gi_choices = (
        gi_unique["normalised_name"]
        .tolist()
    )

    gi_lookup = (
        gi_unique
        .set_index("normalised_name")
        .to_dict("index")
    )


    # ---------------------------------------------------------
    # 6. FUZZY MATCH EACH UNMATCHED FOOD
    # ---------------------------------------------------------

    results = []

    for _, row in unmatched_unique.iterrows():

        query = row["normalised_name"]

        best_match = process.extractOne(
            query,
            gi_choices,
            scorer=fuzz.WRatio
        )

        if best_match is None:
            continue

        matched_name, score, _ = best_match

        reference = gi_lookup[
            matched_name
        ]

        results.append(
            {
                "glucofy_food":
                    row["name"],

                "glucofy_category":
                    row["category"],

                "normalised_glucofy_name":
                    query,

                "gi_reference_food":
                    reference["food"],

                "gi_reference_category":
                    reference["food_category"],

                "normalised_reference_name":
                    matched_name,

                "similarity_score":
                    round(float(score), 2),

                "gi":
                    reference["gi"],

                "gload_reference":
                    reference["gload"]
            }
        )


    fuzzy_df = pd.DataFrame(results)


    # ---------------------------------------------------------
    # 7. ADD THRESHOLD FLAGS
    # ---------------------------------------------------------

    thresholds = [95, 90, 85, 80]

    for threshold in thresholds:

        fuzzy_df[
            f"score_ge_{threshold}"
        ] = (
            fuzzy_df["similarity_score"]
            >= threshold
        )


    # ---------------------------------------------------------
    # 8. SAVE ALL FUZZY CANDIDATES
    # ---------------------------------------------------------

    fuzzy_df = fuzzy_df.sort_values(
        by="similarity_score",
        ascending=False
    )

    fuzzy_df.to_csv(
        OUTPUT_FILE,
        index=False
    )


    # ---------------------------------------------------------
    # 9. CALCULATE SUMMARY
    # ---------------------------------------------------------

    total_glucofy_unique = (
        glucofy["normalised_name"]
        .nunique()
    )

    existing_normalised_matches = (
        already_matched["normalised_name"]
        .nunique()
    )

    unmatched_unique_count = (
        unmatched_unique[
            "normalised_name"
        ].nunique()
    )


    print("=" * 75)
    print("FUZZY CROSS-DATASET MATCHING")
    print("=" * 75)

    print(
        f"\nTotal Glucofy unique foods: "
        f"{total_glucofy_unique}"
    )

    print(
        f"Existing exact/normalised matches: "
        f"{existing_normalised_matches}"
    )

    print(
        f"Foods entering fuzzy matching: "
        f"{unmatched_unique_count}"
    )

    print(
        f"GI reference unique foods: "
        f"{len(gi_choices)}"
    )


    print("\n" + "=" * 75)
    print("FUZZY THRESHOLD RESULTS")
    print("=" * 75)


    summary_lines = []

    for threshold in thresholds:

        count = int(
            (
                fuzzy_df[
                    "similarity_score"
                ] >= threshold
            ).sum()
        )

        fuzzy_candidate_rate = (
            count /
            unmatched_unique_count * 100
            if unmatched_unique_count
            else 0
        )

        overall_candidate_coverage = (
            (
                existing_normalised_matches
                + count
            )
            /
            total_glucofy_unique
            * 100
            if total_glucofy_unique
            else 0
        )

        line = (
            f"Threshold >= {threshold}: "
            f"{count} fuzzy candidates | "
            f"{fuzzy_candidate_rate:.2f}% "
            f"of unmatched foods | "
            f"{overall_candidate_coverage:.2f}% "
            f"overall candidate coverage"
        )

        summary_lines.append(line)

        print(line)


    # ---------------------------------------------------------
    # 10. SIMILARITY SCORE DISTRIBUTION
    # ---------------------------------------------------------

    print("\n" + "=" * 75)
    print("SIMILARITY SCORE DISTRIBUTION")
    print("=" * 75)

    bins = [
        (95, 100),
        (90, 95),
        (85, 90),
        (80, 85),
        (70, 80),
        (0, 70)
    ]

    distribution_lines = []

    for lower, upper in bins:

        if upper == 100:

            count = int(
                (
                    fuzzy_df[
                        "similarity_score"
                    ] >= lower
                ).sum()
            )

            label = f"{lower}-100"

        else:

            count = int(
                (
                    (
                        fuzzy_df[
                            "similarity_score"
                        ] >= lower
                    )
                    &
                    (
                        fuzzy_df[
                            "similarity_score"
                        ] < upper
                    )
                ).sum()
            )

            label = f"{lower}-{upper}"

        line = (
            f"Score {label}: {count}"
        )

        distribution_lines.append(line)

        print(line)


    # ---------------------------------------------------------
    # 11. DISPLAY HIGH-CONFIDENCE EXAMPLES
    # ---------------------------------------------------------

    print("\n" + "=" * 75)
    print("TOP FUZZY CANDIDATES")
    print("=" * 75)

    top_examples = fuzzy_df[
        [
            "glucofy_food",
            "gi_reference_food",
            "similarity_score",
            "glucofy_category",
            "gi_reference_category",
            "gi"
        ]
    ].head(30)

    print(
        top_examples.to_string(
            index=False
        )
    )


    # ---------------------------------------------------------
    # 12. SAVE SUMMARY TEXT
    # ---------------------------------------------------------

    with open(
        SUMMARY_FILE,
        "w",
        encoding="utf-8"
    ) as file:

        file.write(
            "FUZZY CROSS-DATASET MATCHING SUMMARY\n"
        )

        file.write(
            "=" * 60 + "\n\n"
        )

        file.write(
            f"Total Glucofy unique foods: "
            f"{total_glucofy_unique}\n"
        )

        file.write(
            f"Existing normalised matches: "
            f"{existing_normalised_matches}\n"
        )

        file.write(
            f"Foods entering fuzzy matching: "
            f"{unmatched_unique_count}\n"
        )

        file.write(
            f"GI reference unique foods: "
            f"{len(gi_choices)}\n\n"
        )

        file.write(
            "FUZZY THRESHOLD RESULTS\n"
        )

        for line in summary_lines:
            file.write(line + "\n")

        file.write(
            "\nSIMILARITY SCORE DISTRIBUTION\n"
        )

        for line in distribution_lines:
            file.write(line + "\n")


    print("\n" + "=" * 75)
    print("FILES CREATED")
    print("=" * 75)

    print(
        f"- {OUTPUT_FILE}"
    )

    print(
        f"- {SUMMARY_FILE}"
    )


    print("\nImportant:")
    print(
        "Fuzzy matches are candidate matches only."
    )

    print(
        "They should not automatically be treated "
        "as authoritative GI matches."
    )


if __name__ == "__main__":
    main()
