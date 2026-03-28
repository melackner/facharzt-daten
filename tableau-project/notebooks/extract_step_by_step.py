"""Step-by-step PDF table extractor (beginner-friendly).

This file implements the very first step: imports and a simple CLI parser.
Run it to see the parsed arguments and confirm you want to continue to the
next step (implementing page extraction).

Next steps (after you confirm):
 - Step 2: implement an `extract_tables_from_pages()` function using pdfplumber
 - Step 3: write extracted tables to CSV
 - Step 4: refine header detection
"""
from pathlib import Path
import argparse
import sys
import re
import pdfplumber
import pandas as pd


def parse_args():
    parser = argparse.ArgumentParser(description="Step-by-step PDF table extractor")
    parser.add_argument("--pdf", help="Path to a PDF file (relative to project root).", required=True)
    parser.add_argument("--pages", help="Page or page range (e.g. 36 or 36-37). Use comma to separate multiple groups.", required=True)
    parser.add_argument("--outdir", help="Output folder for CSVs (default: data/processed)", default="data/processed")
    parser.add_argument("--write", action="store_true", help="If set, write cleaned CSVs to outdir after previewing")
    return parser.parse_args()


def main():
    args = parse_args()

    pdf_path = Path(args.pdf)
    outdir = Path(args.outdir)

    print("Step 1: parsed arguments")
    print(f" PDF: {pdf_path}")
    print(f" Pages spec: {args.pages}")
    print(f" Output dir: {outdir}")

    if not pdf_path.exists():
        print(f"ERROR: PDF not found: {pdf_path}")
        sys.exit(2)

    # Step 2: extract tables from the specified pages and show a preview.
    spec = args.pages.strip()
    if "," in spec:
        # support comma-separated groups (not used here)
        group = spec.split(",")[0]
    else:
        group = spec

    if "-" in group:
        a, b = group.split("-", 1)
        a, b = int(a), int(b)
        page_indices = list(range(a - 1, b))
    else:
        page_indices = [int(group) - 1]

    print(f"Step 2: extracting tables from pages: {[p+1 for p in page_indices]}")

    previews = []
    with pdfplumber.open(pdf_path) as pdf:
        for p in page_indices:
            if p < 0 or p >= len(pdf.pages):
                print(f" Page {p+1} out of range, skipping")
                continue
            page = pdf.pages[p]
            try:
                tables = page.extract_tables()
            except Exception as e:
                print(f" Error extracting tables from page {p+1}: {e}")
                continue
            print(f" Page {p+1}: found {len(tables)} table(s)")
            for ti, tbl in enumerate(tables, start=1):
                df = pd.DataFrame(tbl)
                # Clean string cells without using DataFrame.applymap (compatibility)
                for c in df.columns:
                    colvals = []
                    for x in df[c].tolist():
                        if isinstance(x, str):
                            colvals.append(x.strip())
                        else:
                            colvals.append(x)
                    df[c] = colvals
                df = df.dropna(how="all")
                if df.empty:
                    print(f"  Table {ti}: empty after cleaning")
                    continue
                previews.append((p + 1, ti, df))
                print(f"  Table {ti} preview (first 3 rows):")
                print(df.head(3).to_string(index=False))

    if not previews:
        print("No tables found in the requested pages.")
        return
    print("\nStep 2 complete: previews shown above.")

    if not args.write:
        print("If these previews look correct, re-run this command with `--write` to save cleaned CSVs to the output folder.")
        print("Example:")
        print(f"  .\\.venv\\Scripts\\python.exe {Path(__file__).parent / 'extract_step_by_step.py'} --pdf {pdf_path} --pages {args.pages} --outdir {outdir} --write")
        return

    # Step 3: write cleaned CSVs. Group tables by table index across pages and write one CSV per group.
    print("Writing cleaned CSVs...")
    from collections import defaultdict

    groups = defaultdict(list)  # key: table index -> list of dfs
    for (page_no, ti, df) in previews:
        groups[ti].append((page_no, df))

    written = []
    for ti, page_df_list in groups.items():
        # sort by page number
        page_df_list.sort(key=lambda x: x[0])
        dfs = [d for _, d in page_df_list]
        combined = pd.concat(dfs, ignore_index=True)

        # Skip leading empty rows
        skip_rows = 0
        for i in range(min(3, len(combined))):
            row = combined.iloc[i]
            non_null = row.notna().sum()
            if non_null == 0 or (non_null == 1 and row.notna().any()):
                skip_rows = i + 1

        # Detect and merge multi-row header
        header = None
        if len(combined) >= skip_rows + 2:
            r0 = combined.iloc[skip_rows].astype(str).tolist()
            r1 = combined.iloc[skip_rows + 1].astype(str).tolist()
            # Count non-empty cells in each row
            non_empty_r0 = sum(1 for x in r0 if isinstance(x, str) and x.strip() and x.lower() != "nan")
            non_empty_r1 = sum(1 for x in r1 if isinstance(x, str) and x.strip() and x.lower() != "nan")
            # If both rows have meaningful content, merge them
            if non_empty_r0 > 0 and non_empty_r1 > 0:
                hdr = []
                for a, b in zip(r0, r1):
                    parts = []
                    if isinstance(a, str) and a.strip() and a.lower() != "nan":
                        val = a.strip().replace('-\n', '').replace('\n', ' ')
                        val = re.sub(r"\s+", " ", val).strip()
                        parts.append(val)
                    if isinstance(b, str) and b.strip() and b.lower() != "nan":
                        val = b.strip().replace('-\n', '').replace('\n', ' ')
                        val = re.sub(r"\s+", " ", val).strip()
                        parts.append(val)
                    h = " ".join(parts).strip()
                    hdr.append(h if h else f"col_{len(hdr)}")
                header = hdr

        if header is not None:
            combined.columns = header
            combined = combined.iloc[skip_rows + 2:].reset_index(drop=True)
        else:
            # fallback: if first row looks like header, use it
            first_row = combined.iloc[skip_rows].astype(str).tolist()
            if any(isinstance(x, str) and re.search(r"[A-Za-z]", x) for x in first_row):
                combined.columns = [re.sub(r"\s+", " ", str(c).strip()) for c in first_row]
                combined = combined.iloc[skip_rows + 1:].reset_index(drop=True)

        combined = combined.dropna(how='all')
        outname = f"{pdf_path.stem}_tables_{ti}.csv"
        outpath = outdir / outname
        outdir.mkdir(parents=True, exist_ok=True)
        combined.to_csv(outpath, index=False, encoding='utf-8')
        written.append(outpath)

    print("Wrote files:")
    for p in written:
        print(f" - {p}")
    print("Done.")


if __name__ == "__main__":
    main()
