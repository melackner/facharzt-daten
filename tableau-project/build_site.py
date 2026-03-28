import csv
import json
import pathlib
import re

DATA_DIR = pathlib.Path(__file__).parent / "data" / "processed"
FACHARZT_CSV = DATA_DIR / "facharztbezeichnung_all_years_long_mapped.csv"
ZUSATZ_CSV = DATA_DIR / "zusatzbezeichnung_all_years_long.csv"
TEMPLATE_PATH = pathlib.Path(__file__).parent / "src" / "template.html"
OUTPUT_PATH = pathlib.Path(__file__).parent / "site" / "index.html"

YEARS = [2019, 2020, 2021, 2022, 2023, 2024]
CHAMBERS = ["NW", "SW", "NB", "SB"]

JS_FILES = [
    pathlib.Path(__file__).parent / "src" / "js" / name
    for name in ["filter.js", "kpi.js", "table.js", "charts.js", "main.js"]
]


def load_facharzt_data(csv_path=FACHARZT_CSV):
    rows = []
    with open(csv_path, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            rows.append({
                "year": int(row["year"]),
                "name": row["canonical_name"],
                "chamber": row["chamber"],
                "count": int(row["count"]),
            })
    return rows


def load_zusatz_data(csv_path=ZUSATZ_CSV):
    rows = []
    with open(csv_path, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            rows.append({
                "year": int(row["year"]),
                "name": row["Zusatzbezeichnung"],
                "chamber": row["chamber"],
                "count": int(row["count"]),
            })
    return rows


def build_series(rows):
    """
    Aggregates raw rows into one entry per (name, chamber) with a counts dict.
    Returns list sorted by total (descending), then name.
    """
    index = {}
    for row in rows:
        key = (row["name"], row["chamber"])
        if key not in index:
            index[key] = {}
        index[key][row["year"]] = index[key].get(row["year"], 0) + row["count"]

    latest_year = max(YEARS)
    prev_year = latest_year - 1
    result = []
    for (name, chamber), year_counts in index.items():
        count_latest = year_counts.get(latest_year, 0)
        count_prev = year_counts.get(prev_year, 0)
        if count_latest > count_prev:
            trend = "up"
        elif count_latest < count_prev:
            trend = "down"
        else:
            trend = "same"
        result.append({
            "name": name,
            "chamber": chamber,
            "counts": {str(y): year_counts.get(y, 0) for y in YEARS},
            "total": count_latest,
            "trend": trend,
        })
    return sorted(result, key=lambda x: (-x["total"], x["name"]))


def build_payload(facharzt_rows, zusatz_rows):
    return {
        "facharzt": build_series(facharzt_rows),
        "zusatz": build_series(zusatz_rows),
        "years": YEARS,
        "chambers": CHAMBERS,
    }


def bundle_js(js_files=JS_FILES):
    """Concatenate JS source files, stripping 'export ' prefixes."""
    parts = []
    for path in js_files:
        code = path.read_text(encoding="utf-8")
        code = re.sub(r'\bexport[ \t]+(?:default[ \t]+)?', '', code)
        parts.append(f"// --- {path.name} ---\n{code}")
    return "\n".join(parts)


def build_site_html(payload, js_bundle, template_path=TEMPLATE_PATH, output_path=OUTPUT_PATH):
    html = template_path.read_text(encoding="utf-8")
    json_str = json.dumps(payload, ensure_ascii=False)
    html = html.replace("__DATA__", json_str)
    html = html.replace("__JS__", js_bundle)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html, encoding="utf-8")


if __name__ == "__main__":
    print("Loading data...")
    facharzt = load_facharzt_data()
    zusatz = load_zusatz_data()
    print(f"  Facharzt rows: {len(facharzt)}")
    print(f"  Zusatz rows:   {len(zusatz)}")
    payload = build_payload(facharzt, zusatz)
    js_bundle = bundle_js()
    build_site_html(payload, js_bundle)
    print(f"Site built -> {OUTPUT_PATH}")
