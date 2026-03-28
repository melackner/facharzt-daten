import pandas as pd
from pathlib import Path
from rapidfuzz import process, fuzz

DATA_DIR = Path(r"C:/Users/melil/Documents/Coding/facharzt-daten/facharzt-daten/tableau-project/data/processed")
INPUT = DATA_DIR / "facharztbezeichnung_all_years_long_mapped.csv"
OUT = DATA_DIR / "mapping_suggestions_facharzt_round2.csv"

NAME_COL = "canonical_name"
THRESHOLD = 93

df = pd.read_csv(INPUT)

names = (
    df[NAME_COL]
    .dropna()
    .astype(str)
    .str.replace(r"\s+", " ", regex=True)
    .str.strip()
    .unique()
)
names = sorted(names)

rows = []
for name in names:
    choices = [n for n in names if n != name]
    best = process.extractOne(name, choices, scorer=fuzz.token_sort_ratio)
    if best:
        match_name, score, _ = best
        if score >= THRESHOLD:
            rows.append(
                {
                    "original_name": name,
                    "suggested_match": match_name,
                    "score": score,
                    "canonical_name": ""
                }
            )

out = pd.DataFrame(rows).sort_values(["score", "original_name"], ascending=[False, True])
out.to_csv(OUT, index=False)
print(f"Saved {len(out)} suggestions to {OUT}")
