"""Final production extractor: extract both Facharzt + Zusatz tables from all PDFs.

Usage:
  python notebooks/extract_final.py --pdf-pattern "data/raw/*.pdf" --outdir data/processed

Extracts pages 36-37 (facharztbezeichnung) and 38-39 (zusatzbezeichnung) from all matching PDFs,
merges them, removes Bezirksärztekammer column, and writes two CSVs.
"""
from pathlib import Path
import argparse
import sys
import re
import glob
import pdfplumber
import pandas as pd
from tqdm import tqdm


def parse_args():
    parser = argparse.ArgumentParser(description="Extract Facharzt and Zusatz tables from PDFs")
    parser.add_argument("--pdf-pattern", help="Glob pattern for PDFs (e.g. 'data/raw/*.pdf')", required=False)
    parser.add_argument("--single-pdf", help="Path to a single PDF to process (overrides pdf-pattern)")
    parser.add_argument("--fach-pages", help="Pages for Facharzt (1-based range like '36-37' or comma list '36,37')")
    parser.add_argument("--zusatz-pages", help="Pages for Zusatz (1-based range like '38-39' or comma list '38,39')")
    parser.add_argument("--outdir", help="Output folder for CSVs (default: data/processed)", default="data/processed")
    return parser.parse_args()


def _parse_pages_arg(pages_arg):
    """Parse a pages argument given as 'N-M' or 'N,M' or single number and return 0-based indices list."""
    if not pages_arg:
        return None
    pages = set()
    parts = [p.strip() for p in str(pages_arg).split(',') if p.strip()]
    for p in parts:
        if '-' in p:
            a, b = p.split('-', 1)
            try:
                a_i = int(a)
                b_i = int(b)
                for x in range(a_i, b_i + 1):
                    pages.add(x - 1)
            except Exception:
                continue
        else:
            try:
                pages.add(int(p) - 1)
            except Exception:
                continue
    return sorted(pages)


def clean_cell(x):
    if x is None:
        return None
    if isinstance(x, str):
        s = x.strip()
        return s if s != "" else None
    return x


def extract_from_pdf_pages(pdf_path: Path, page_indices):
    """Extract tables from given page indices."""
    dfs = []
    
    def _fix_mojibake(x):
        """Fix UTF-8 bytes decoded as latin1."""
        if not isinstance(x, str):
            return x
        try:
            # Try latin1 -> utf-8
            fixed = x.encode('latin1').decode('utf-8')
            if any(c in fixed for c in 'äöüßÄÖÜ'):
                return fixed
        except Exception:
            pass
        return x
    
    with pdfplumber.open(pdf_path) as pdf:
        for i in page_indices:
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
                # Clean string cells and fix mojibake
                for c in df.columns:
                    colvals = []
                    for x in df[c].tolist():
                        if isinstance(x, str):
                            x = x.strip()
                            x = _fix_mojibake(x)
                            colvals.append(x)
                        else:
                            colvals.append(x)
                    df[c] = colvals
                
                df = df.dropna(how="all")
                if df.empty:
                    continue
                dfs.append(df)
    return dfs


def merge_headers_and_clean(dfs):
    """Merge multi-row headers, remove Bezirksärztekammer, and return cleaned DataFrame."""
    if not dfs:
        return None
    
    combined = pd.concat(dfs, ignore_index=True)
    
    # Skip leading empty rows
    skip_rows = 0
    for i in range(min(3, len(combined))):
        row = combined.iloc[i]
        non_null = row.notna().sum()
        if non_null == 0 or (non_null == 1 and row.notna().any()):
            skip_rows = i + 1

    # Conservative header detection: treat a row as header-like if it
    # contains alphabetic text but few numeric cells. This avoids dropping
    # rows that look like data (e.g., "Ärztliches Qualitätsmanagement").
    def _is_numeric_cell(x):
        try:
            if x is None:
                return False
            s = str(x).strip()
            if s == "":
                return False
            s2 = s.replace('%', '').replace(',', '.').replace(' ', '')
            float(s2)
            return True
        except Exception:
            return False

    def _is_header_like(row_vals):
        num_cnt = 0
        alpha_cnt = 0
        for v in row_vals:
            if v is None:
                continue
            s = str(v).strip()
            if s == "":
                continue
            if _is_numeric_cell(s):
                num_cnt += 1
            if re.search(r"[A-Za-zÄÖÜäöüß]", s):
                alpha_cnt += 1
        # header-like: contains letters and not many numeric cells
        return (alpha_cnt >= 1) and (num_cnt <= 1)

    header = None
    data_start = skip_rows
    if len(combined) > skip_rows:
        r0 = combined.iloc[skip_rows].tolist()
        r0_is_header = _is_header_like(r0)
        if len(combined) > skip_rows + 1:
            r1 = combined.iloc[skip_rows + 1].tolist()
            r1_is_header = _is_header_like(r1)
        else:
            r1 = None
            r1_is_header = False

        if r0_is_header and r1_is_header:
            # merge two header rows
            hdr = []
            for a, b in zip([str(x) if x is not None else "" for x in r0], [str(x) if x is not None else "" for x in r1]):
                parts = []
                if a.strip() and a.lower() != "nan":
                    val = a.strip().replace('-\n', '').replace('\n', ' ')
                    val = re.sub(r"\s+", " ", val).strip()
                    parts.append(val)
                if b.strip() and b.lower() != "nan":
                    val = b.strip().replace('-\n', '').replace('\n', ' ')
                    val = re.sub(r"\s+", " ", val).strip()
                    parts.append(val)
                h = " ".join(parts).strip()
                hdr.append(h if h else f"col_{len(hdr)}")
            header = hdr
            data_start = skip_rows + 2
        elif r1_is_header:
            # only second row is header-like
            r1_clean = [re.sub(r"\s+", " ", str(x).strip()).replace('-\n', '').replace('\n', ' ') for x in r1]
            header = [re.sub(r"Bezirksärztekammer\s*", "", h).strip() if h else f"col_{i}" for i, h in enumerate(r1_clean)]
            data_start = skip_rows + 2 if r0_is_header else skip_rows + 1
        elif r0_is_header:
            # only first row is header-like
            r0_clean = [re.sub(r"\s+", " ", str(x).strip()).replace('-\n', '').replace('\n', ' ') for x in r0]
            header = [re.sub(r"Bezirksärztekammer\s*", "", h).strip() if h else f"col_{i}" for i, h in enumerate(r0_clean)]
            data_start = skip_rows + 1
        else:
            header = None

    if header is not None:
        # Clean header and assign
        header = [h if h else f"col_{i}" for i, h in enumerate(header)]
        combined.columns = header
        # Keep rows from data_start onwards, but ensure we didn't accidentally
        # drop rows that look like data: if the first remaining row doesn't
        # contain numeric counts in expected numeric columns, shift start back.
        keep_after = combined.iloc[data_start:].reset_index(drop=True)
        if len(keep_after) > 0:
            first = keep_after.iloc[0]
            num_count = 0
            # examine up to next 5 columns for numeric counts
            for v in first[1:6]:
                if _is_numeric_cell(v):
                    num_count += 1
            if num_count < 1 and data_start > skip_rows:
                # likely we dropped a data row; try to include one row earlier
                data_start = max(skip_rows, data_start - 1)
                keep_after = combined.iloc[data_start:].reset_index(drop=True)
        combined = keep_after
    else:
        # No clear header detected: if the first non-skip row contains letters,
        # treat it as header; otherwise leave as-is.
        if len(combined) > skip_rows:
            first_row = combined.iloc[skip_rows].astype(str).tolist()
            if any(isinstance(x, str) and re.search(r"[A-Za-zÄÖÜäöüß]", x) for x in first_row):
                combined.columns = [re.sub(r"\s+", " ", str(c).strip()) for c in first_row]
                combined = combined.iloc[skip_rows + 1:].reset_index(drop=True)

    combined = combined.dropna(how='all')

    return combined


def main():
    args = parse_args()
    
    # Require either a glob pattern or a single-pdf path
    if not args.pdf_pattern and not args.single_pdf:
        print("Error: either --pdf-pattern or --single-pdf must be provided.")
        sys.exit(2)

    pdf_pattern = args.pdf_pattern
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    # If single-pdf is provided, override pattern and use that file only
    matched = []
    if args.single_pdf:
        matched = [str(args.single_pdf)]
    else:
        matched = sorted(glob.glob(pdf_pattern))
    if not matched:
        if args.single_pdf:
            print(f"No PDF found at: {args.single_pdf}")
        else:
            print(f"No PDFs matched pattern: {pdf_pattern}")
        sys.exit(1)

    print(f"Found {len(matched)} PDF(s)")

    # Determine page indices (defaults for tb2024: Facharzt 36-37, Zusatz 38-39)
    default_fach_pages = [35, 36]
    default_zusatz_pages = [37, 38]
    fach_pages = _parse_pages_arg(args.fach_pages) or default_fach_pages
    zusatz_pages = _parse_pages_arg(args.zusatz_pages) or default_zusatz_pages

    # Extract and merge Facharztbezeichnung (pages provided are 1-based)
    print("\nExtracting Facharztbezeichnung (pages 36-37)...")
    facharzt_dfs = []
    for pdf_file in tqdm(matched, desc="Facharzt"):
        dfs = extract_from_pdf_pages(Path(pdf_file), fach_pages)
        facharzt_dfs.extend(dfs)

    if facharzt_dfs:
        facharzt = merge_headers_and_clean(facharzt_dfs)
        if facharzt is not None and not facharzt.empty:
            out_path = outdir / "facharztbezeichnung.csv"
            facharzt.to_csv(out_path, index=False, encoding='utf-8-sig')
            print(f"Wrote {out_path} ({len(facharzt)} rows)")

    # Extract and merge Zusatzbezeichnung (pages 38-39 in 1-based = 37-38 in 0-based)
    print("\nExtracting Zusatzbezeichnung...")
    zusatz_dfs = []
    for pdf_file in tqdm(matched, desc="Zusatz"):
        dfs = extract_from_pdf_pages(Path(pdf_file), zusatz_pages)
        zusatz_dfs.extend(dfs)

    if zusatz_dfs:
        zusatz = merge_headers_and_clean(zusatz_dfs)
        if zusatz is not None and not zusatz.empty:
            # Try to fix common mojibake issues where UTF-8 bytes were decoded using latin1
            def _fix_mojibake_in_frame(df):
                def _fix_text(s):
                    if not isinstance(s, str):
                        return s
                    # Try latin1 -> utf-8 conversion
                    try:
                        s2 = s.encode('latin1').decode('utf-8')
                        # Accept if result contains German umlauts or appears valid UTF-8
                        if any(c in s2 for c in 'äöüßÄÖÜ'):
                            return s2
                        # Fallback: accept if it has more printable content
                        if len([c for c in s2 if ord(c) < 127]) > len([c for c in s if ord(c) < 127]):
                            return s2
                    except Exception:
                        pass
                    return s

                for col in df.columns:
                    try:
                        df[col] = df[col].apply(_fix_text)
                    except Exception:
                        # best-effort: if apply fails, silently continue
                        pass
                return df

            zusatz = _fix_mojibake_in_frame(zusatz)

            # Enforce the canonical column names for the Zusatz table's first six columns
            expected_cols = ["Zusatzbezeichnung", "NW", "NB", "SB", "SW", "Summe"]
            current_cols = list(zusatz.columns)
            new_cols = []
            for i, _ in enumerate(current_cols):
                if i < len(expected_cols):
                    new_cols.append(expected_cols[i])
                else:
                    new_cols.append(current_cols[i])
            zusatz.columns = new_cols

            out_path = outdir / "zusatzbezeichnung.csv"
            zusatz.to_csv(out_path, index=False, encoding='utf-8-sig')
            print(f"Wrote {out_path} ({len(zusatz)} rows)")

    print("\nDone.")


if __name__ == "__main__":
    main()
