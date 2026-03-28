import re
from pathlib import Path
import pandas as pd

DATA_DIR = Path(r"C:/Users/melil/Documents/Coding/facharzt-daten/facharzt-daten/tableau-project/data/processed")  # change this
OUT_DIR = DATA_DIR

CHAMBER_COLS = ["NW", "NB", "SB", "SW"]

def year_from_filename(path: Path) -> int:
    # pulls the first 2 or 4 digit year-like number from the filename
    m = re.search(r"(20\d{2}|\d{2})", path.stem)
    if not m:
        raise ValueError(f"Could not infer year from filename: {path.name}")
    y = m.group(1)
    return int(y) if len(y) == 4 else int("20" + y)

def to_long(df: pd.DataFrame, year: int, label_col: str, source_file: str) -> pd.DataFrame:
    missing = [c for c in CHAMBER_COLS if c not in df.columns]
    if missing:
        raise ValueError(f"Missing chamber columns {missing} in {source_file}")

    long_df = df.melt(
        id_vars=[label_col],
        value_vars=CHAMBER_COLS,
        var_name="chamber",
        value_name="count"
    )

    long_df["year"] = year
    long_df["source_file"] = source_file

    # clean types
    long_df["count"] = pd.to_numeric(long_df["count"], errors="coerce").fillna(0).astype(int)

    # normalize whitespace
    long_df[label_col] = (
        long_df[label_col]
        .astype(str)
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
    )

    # reorder
    return long_df[["year", label_col, "chamber", "count", "source_file"]]

def build_dataset(prefix: str, label_col: str, out_name: str) -> pd.DataFrame:
    files = sorted(DATA_DIR.glob(f"{prefix}*.csv"))
    if not files:
        raise FileNotFoundError(f"No files found for pattern: {prefix}*.csv in {DATA_DIR}")

    frames = []
    for f in files:
        year = year_from_filename(f)
        df = pd.read_csv(f)

        # defensive: sometimes the first column header differs slightly
        if label_col not in df.columns:
            # fallback: assume first column is the label column
            df = df.rename(columns={df.columns[0]: label_col})

        frames.append(to_long(df, year, label_col, f.name))

    out = pd.concat(frames, ignore_index=True)
    out.to_csv(OUT_DIR / out_name, index=False)
    return out

# Build both datasets
fach_long = build_dataset("facharztbezeichnung", "Facharztbezeichnung", "facharztbezeichnung_all_years_long.csv")
zusatz_long = build_dataset("zusatzbezeichnung", "Zusatzbezeichnung", "zusatzbezeichnung_all_years_long.csv")

print("Done.")
print("Facharzt rows:", len(fach_long))
print("Zusatz rows:", len(zusatz_long))
