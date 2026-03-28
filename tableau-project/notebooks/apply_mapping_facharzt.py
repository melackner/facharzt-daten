import pandas as pd

INPUT = "facharztbezeichnung_all_years_long.csv"
MAPPING = "name_mapping_facharzt.csv"
NAME_COL = "Facharztbezeichnung"
OUT = "facharztbezeichnung_all_years_long_mapped.csv"

# load
df = pd.read_csv(INPUT)
map_df = pd.read_csv(MAPPING)

# normalize text (prevents whitespace mismatches)
def clean(s):
    return (
        s.astype(str)
         .str.replace(r"\s+", " ", regex=True)
         .str.strip()
    )

df[NAME_COL] = clean(df[NAME_COL])
map_df["original_name"] = clean(map_df["original_name"])
map_df["canonical_name"] = clean(map_df["canonical_name"])

# rename for merge clarity
df = df.rename(columns={NAME_COL: "original_name"})

# left join mapping
merged = df.merge(map_df, on="original_name", how="left")

# fallback rule: if not mapped, keep original
merged["canonical_name"] = merged["canonical_name"].fillna(merged["original_name"])

# reorder columns
merged = merged[
    ["year", "original_name", "canonical_name", "chamber", "count", "source_file"]
]

merged.to_csv(OUT, index=False)

print("Rows:", len(merged))
print("Mapped rows:", (merged["canonical_name"] != merged["original_name"]).sum())
print("Created:", OUT)
