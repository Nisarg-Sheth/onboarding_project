import pandas as pd
from pathlib import Path


def load_dataset(file_path):
    """
    Load CSV or Excel dataset.
    """
    file_path = Path(file_path)

    if file_path.suffix.lower() == ".csv":
        return pd.read_csv(file_path)

    if file_path.suffix.lower() in [".xlsx", ".xls"]:
        return pd.read_excel(file_path)

    raise ValueError(f"Unsupported file type: {file_path.suffix}")


def normalise_name(series):
    """
    Create a simple normalised food name for later cross-dataset matching.
    """
    return (
        series.astype(str)
        .str.lower()
        .str.strip()
        .str.replace(r"[^a-z0-9 ]", " ", regex=True)
        .str.replace(r"\s+", " ", regex=True)
    )


def profile_dataset(df, dataset_name):
    """
    Print basic quantitative EDA for a dataset.
    """
    print("\n" + "=" * 60)
    print(f"DATASET: {dataset_name}")
    print("=" * 60)

    print(f"Rows: {len(df)}")
    print(f"Columns: {len(df.columns)}")

    print("\nCOLUMN NAMES")
    print(df.columns.tolist())

    print("\nDATA TYPES")
    print(df.dtypes)

    print("\nMISSING VALUES (%)")
    missing = (df.isna().mean() * 100).sort_values(ascending=False)
    print(missing.round(2))

    print("\nDUPLICATE ROWS")
    print(df.duplicated().sum())

    print("\nUNIQUE VALUES PER COLUMN")
    print(df.nunique().sort_values(ascending=False))

    numeric_df = df.select_dtypes(include="number")

    if len(numeric_df.columns) >= 2:
        print("\nPEARSON CORRELATION")
        print(numeric_df.corr(method="pearson").round(3))

        print("\nSPEARMAN CORRELATION")
        print(numeric_df.corr(method="spearman").round(3))
    else:
        print("\nNot enough numeric columns for correlation analysis.")


if __name__ == "__main__":

    # Replace this path when running EDA on each real dataset.
    FILE_PATH = "nutrition_food_dataset.csv"

    DATASET_NAME = "Example Dataset"

    df = load_dataset(FILE_PATH)

    profile_dataset(df, DATASET_NAME)
