"""Extract tables from PDFs in data/raw/ and write CSVs to data/processed/.

Usage examples:
  # targeted extraction from tb2024.pdf
  python notebooks/extract_tables.py --pdf data/raw/tb2024.pdf --pages 36-37 --name facharztbezeichnung --pages 38-39 --name zusatzbezeichnung

  # fallback (scan all PDFs and group similar tables)
  python notebooks/extract_tables.py

Notes:
- Page numbers are 1-based (user-friendly). Ranges are inclusive.
- Output CSVs are written to data/processed/.
"""
from pathlib import Path
import re
import argparse
import glob
import pdfplumber
import pandas as pd
from tqdm import tqdm


BASE_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = BASE_DIR / "data" / "raw"
OUT_DIR = BASE_DIR / "data" / "processed"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def clean_cell(x):
    if x is None:
        return None
    if isinstance(x, str):
        s = x.strip()
        return s if s != "" else None
    return x


def normalize_columns(cols):
    return tuple(re.sub(r"\s+", " ", str(c).strip()) for c in cols)


def extract_tables_from_pages(pdf_path: Path, page_indices):
    """Return list of DataFrame objects extracted from the given page indices of pdf_path."""
    dfs = []
    with pdfplumber.open(pdf_path) as pdf:
        for i in tqdm(page_indices, desc=f"{pdf_path.name} pages", leave=False):
            if i < 0 or i >= len(pdf.pages):
                continue
            page = pdf.pages[i]
            try:
                tables = page.extract_tables()
            except Exception:
                continue
            for tbl in tables:
                if not tbl:
                    continue
                df = pd.DataFrame(tbl)
                df = df.applymap(clean_cell)
                df = df.dropna(how="all")
                if df.empty:
                    continue

                # detect header row: if first row contains letters -> header
                first_row = df.iloc[0].astype(str).tolist()
                if any(re.search(r"[A-Za-z]", str(x)) for x in first_row):
                    df.columns = [str(x).strip() for x in first_row]
                    df = df.iloc[1:].reset_index(drop=True)
                else:
                    df.columns = [f"col_{i}" for i in range(len(df.columns))]

                df.columns = [re.sub(r"\s+", " ", str(c).strip()) for c in df.columns]
                df = df.dropna(how="all", axis=1)
                if df.empty:
                    continue

                dfs.append(df)
    return dfs


def run_targeted(pdf_pattern, page_specs, names):
    """Extract specified page ranges (page_specs) from all PDFs matching pdf_pattern and write named CSVs.

    page_specs: list of strings like '36-37' or '36'
    names: list of output base names (no extension)
    """
    matched = sorted(glob.glob(pdf_pattern))
    if not matched:
        matched = sorted(glob.glob(str(RAW_DIR / pdf_pattern)))
    if not matched:
        print(f"No PDF files matched pattern: {pdf_pattern}")
        return

    if len(page_specs) != len(names):
        print("--pages and --name must be provided the same number of times.")
        return

    # parse page ranges into lists of 0-based indices
    page_groups = []
    for spec in page_specs:
        if "-" in spec:
            a, b = spec.split("-", 1)
            a, b = int(a), int(b)
            page_groups.append(list(range(a - 1, b)))
        else:
            n = int(spec)
            page_groups.append([n - 1])

    for pg, outname in zip(page_groups, names):
        dfs_all = []
        for pdf_file in matched:
            dfs = extract_tables_from_pages(Path(pdf_file), pg)
            dfs_all.extend(dfs)
        if not dfs_all:
            print(f"No tables found for {outname} on pages {pg}")
            continue
        outdf = pd.concat(dfs_all, ignore_index=True)
        out_path = OUT_DIR / f"{outname}.csv"
        outdf.to_csv(out_path, index=False)
        print(f"Wrote {out_path} ({len(outdf)} rows, {len(outdf.columns)} cols)")


def run_fallback_scan():
    """Scan all PDFs in RAW_DIR, group tables by column headers and write table_*.csv outputs."""
    pdf_files = sorted(RAW_DIR.glob("*.pdf"))
    if not pdf_files:
        print(f"No PDF files found in {RAW_DIR}. Place PDFs there and re-run.")
        return

    schemas = {}
    for pdf in pdf_files:
        with pdfplumber.open(pdf) as pdfobj:
            for i in range(len(pdfobj.pages)):
                dfs = extract_tables_from_pages(pdf, [i])
                for df in dfs:
                    key = normalize_columns(df.columns)
                    schemas.setdefault(key, []).append(df)

    if not schemas:
        print("No tables detected.")
        return

    for idx, (schema, dfs) in enumerate(schemas.items(), start=1):
        try:
            out = pd.concat(dfs, ignore_index=True)
        except ValueError:
            print(f"Skipping empty group {idx}")
            continue
        out_path = OUT_DIR / f"table_{idx}.csv"
        out.to_csv(out_path, index=False)
        print(f"Wrote {out_path} ({len(out)} rows, {len(out.columns)} cols)")


def main():
    parser = argparse.ArgumentParser(description="Extract tables from PDFs.")
    parser.add_argument("--pdf", help="PDF file or glob pattern (relative to project root or absolute).", required=False)
    parser.add_argument("--pages", action="append", help="Page range like 36-37 or single page 36. Repeat for multiple outputs.")
    parser.add_argument("--name", action="append", help="Output CSV name (no extension). Repeat to match --pages order.")
    args = parser.parse_args()

    if args.pdf and args.pages and args.name:
        run_targeted(args.pdf, args.pages, args.name)
        return

    # otherwise run fallback scan
    run_fallback_scan()


if __name__ == "__main__":
    main()
"""Extract tables from PDFs in data/raw/ and write CSVs to data/processed/.

Basic strategy:
- Use pdfplumber to read every page and extract tables.
- Normalize detected tables and group by column headers (or column count).
- Produce up to two output CSVs (table_1.csv, table_2.csv) in data/processed/.

Place your 6 PDF files (or their folder) in ../data/raw/ and run this script.
"""
from pathlib import Path
import re
import argparse
import glob
    parser = argparse.ArgumentParser(description="Extract tables from PDFs.")
    parser.add_argument("--pdf", help="PDF file or glob pattern (relative to project root or absolute).", required=False)
    parser.add_argument("--pages", action="append", help="Page range like 36-37 or single page 36. Repeat for multiple outputs.")
    parser.add_argument("--name", action="append", help="Output CSV name (no extension). Repeat to match --pages order.")
    args = parser.parse_args()
import pdfplumber
import pandas as pd
from tqdm import tqdm


BASE_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = BASE_DIR / "data" / "raw"
OUT_DIR = BASE_DIR / "data" / "processed"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def clean_cell(x):
    if x is None:
        return None
    if isinstance(x, str):
        s = x.strip()
        return s if s != "" else None
    return x


def normalize_columns(cols):
    return tuple(re.sub(r"\s+", " ", str(c).strip()) for c in cols)


def extract_from_pdf_pages(pdf_path, page_indices):
    if args.pdf and args.pages and args.name:
        # run targeted extraction: pages and names are parallel lists
        pdf_pattern = args.pdf
        matched = sorted(glob.glob(pdf_pattern))
        if not matched:
            # try relative to RAW_DIR
            matched = sorted(glob.glob(str(RAW_DIR / pdf_pattern)))
        if not matched:
            print(f"No PDF files matched pattern: {pdf_pattern}")
            return

        if len(args.pages) != len(args.name):
            print("--pages and --name must be provided the same number of times.")
            return

        # parse page ranges into lists of 0-based indices
        page_groups = []
        for spec in args.pages:
            if "-" in spec:
                a, b = spec.split("-", 1)
                a, b = int(a), int(b)
                page_groups.append(list(range(a - 1, b)))
            else:
                n = int(spec)
                page_groups.append([n - 1])

        # For each named group, extract from all matched PDFs and concat
        for pg, outname in zip(page_groups, args.name):
            dfs_all = []
            for pdf_file in matched:
                dfs = extract_from_pdf_pages(Path(pdf_file), pg)
                dfs_all.extend(dfs)
            if not dfs_all:
                print(f"No tables found for {outname} on pages {pg}")
                continue
            outdf = pd.concat(dfs_all, ignore_index=True)
            out_path = OUT_DIR / f"{outname}.csv"
            outdf.to_csv(out_path, index=False)
            print(f"Wrote {out_path} ({len(outdf)} rows, {len(outdf.columns)} cols)")
        print("Done.")
        return
    dfs = []
    with pdfplumber.open(pdf_path) as pdf:
        for i in tqdm(page_indices, desc=f"{pdf_path.name} pages", leave=False):
            if i < 0 or i >= len(pdf.pages):
                continue
            page = pdf.pages[i]
            try:
                tables = page.extract_tables()
            except Exception:
                continue
            for tbl in tables:
                if not tbl:
                    continue
                df = pd.DataFrame(tbl)
                df = df.applymap(clean_cell)
                df = df.dropna(how="all")
                if df.empty:
                    continue

                # detect header row: if first row contains letters -> header
                first_row = df.iloc[0].astype(str).tolist()
                if any(re.search(r"[A-Za-z]", str(x)) for x in first_row):
                    df.columns = [str(x).strip() for x in first_row]
                    df = df.iloc[1:].reset_index(drop=True)
                else:
                    df.columns = [f"col_{i}" for i in range(len(df.columns))]

                df.columns = [re.sub(r"\s+", " ", str(c).strip()) for c in df.columns]
                df = df.dropna(how="all", axis=1)
                if df.empty:
                    continue

                dfs.append(df)
    return dfs


def main():
    pdf_files = sorted(RAW_DIR.glob("*.pdf"))
    if not pdf_files:
        print(f"No PDF files found in {RAW_DIR}. Place PDFs there and re-run.")
        return

    schemas = {}
    for pdf in pdf_files:
        extract_from_pdf(pdf, schemas)

    if not schemas:
        print("No tables detected.")
        return

    for idx, (schema, dfs) in enumerate(schemas.items(), start=1):
        try:
            out = pd.concat(dfs, ignore_index=True)
        except ValueError:
            print(f"Skipping empty group {idx}")
            continue
        out_path = OUT_DIR / f"table_{idx}.csv"
        out.to_csv(out_path, index=False)
        print(f"Wrote {out_path} ({len(out)} rows, {len(out.columns)} cols)")

    print("Done.")


if __name__ == "__main__":
    main()
