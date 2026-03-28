"""Extract facharzt and zusatz tables from a single PDF and save year-specific CSVs.

Usage:
  python notebooks/extract_yearly.py --pdf tableau-project/data/raw/tb2022.pdf.pdf --year 2022 --outdir data/processed
"""
from pathlib import Path
import argparse
import sys
import re
import pdfplumber
import pandas as pd


def parse_args():
    parser = argparse.ArgumentParser(description="Extract and save Facharzt and Zusatz tables for a specific year")
    parser.add_argument("--pdf", help="Path to PDF file", required=True)
    parser.add_argument("--year", help="Year (e.g., 2022)", required=True)
    parser.add_argument("--outdir", help="Output folder for CSVs (default: data/processed)", default="data/processed")
    return parser.parse_args()


def extract_from_pdf_pages(pdf_path: Path, page_indices):
    """Extract tables from given page indices."""
    dfs = []
    
    def _fix_mojibake(x):
        """Fix UTF-8 bytes decoded as latin1."""
        if not isinstance(x, str):
            return x
        try:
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
    """Detect if a row looks like a header (letters + few numbers)."""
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
    return (alpha_cnt >= 1) and (num_cnt <= 1)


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
            r1_clean = [re.sub(r"\s+", " ", str(x).strip()).replace('-\n', '').replace('\n', ' ') for x in r1]
            header = [re.sub(r"Bezirksärztekammer\s*", "", h).strip() if h else f"col_{i}" for i, h in enumerate(r1_clean)]
            data_start = skip_rows + 2 if r0_is_header else skip_rows + 1
        elif r0_is_header:
            r0_clean = [re.sub(r"\s+", " ", str(x).strip()).replace('-\n', '').replace('\n', ' ') for x in r0]
            header = [re.sub(r"Bezirksärztekammer\s*", "", h).strip() if h else f"col_{i}" for i, h in enumerate(r0_clean)]
            data_start = skip_rows + 1
        else:
            header = None

    if header is not None:
        header = [h if h else f"col_{i}" for i, h in enumerate(header)]
        combined.columns = header
        keep_after = combined.iloc[data_start:].reset_index(drop=True)
        if len(keep_after) > 0:
            first = keep_after.iloc[0]
            num_count = 0
            for v in first[1:6]:
                if _is_numeric_cell(v):
                    num_count += 1
            if num_count < 1 and data_start > skip_rows:
                data_start = max(skip_rows, data_start - 1)
                keep_after = combined.iloc[data_start:].reset_index(drop=True)
        combined = keep_after
    else:
        if len(combined) > skip_rows:
            first_row = combined.iloc[skip_rows].astype(str).tolist()
            if any(isinstance(x, str) and re.search(r"[A-Za-zÄÖÜäöüß]", x) for x in first_row):
                combined.columns = [re.sub(r"\s+", " ", str(c).strip()) for c in first_row]
                combined = combined.iloc[skip_rows + 1:].reset_index(drop=True)

    combined = combined.dropna(how='all')
    return combined


def main():
    args = parse_args()
    
    pdf_path = Path(args.pdf)
    year = args.year
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    if not pdf_path.exists():
        print(f"Error: PDF not found: {pdf_path}")
        sys.exit(1)

    print(f"Extracting tables from {pdf_path.name} (year {year})...\n")

    # Extract ALL tables from all pages (PDFs are already reduced to just the needed pages)
    with pdfplumber.open(pdf_path) as pdf:
        print(f"PDF has {len(pdf.pages)} page(s). Extracting all tables...\n")
        all_dfs = extract_from_pdf_pages(pdf_path, list(range(len(pdf.pages))))
    
    if not all_dfs:
        print("Error: No tables found in PDF")
        sys.exit(1)
    
    print(f"Found {len(all_dfs)} table(s). Attempting to split by type...\n")

    # Detect table types by examining the header or examining data rows more carefully
    facharzt_dfs = []
    zusatz_dfs = []
    
    for df in all_dfs:
        if len(df) == 0:
            continue
        
        # Check if the header row contains the table type keyword
        first_row_str = ' '.join(str(x).lower() for x in df.iloc[0, :5])
        
        if 'zusatz' in first_row_str:
            zusatz_dfs.append(df)
        elif 'facharzt' in first_row_str:
            # But check the whole table: if it contains Zusatz keywords, it's likely a mixed/continuation table
            data_sample = ' '.join(str(x).lower() for x in df.iloc[1:, 0])
            # Check for keywords that indicate Zusatz specialties
            zusatz_indicators = [
                'kinder-endokrinologie', 'kinder-gastroenterologie', 'kinder-nephrologie', 
                'akupunktur', 'labordiagnostik', 'manuelle medizin', 'naturheilverfahren',
                'notfallmedizin', 'palliativmedizin', 'phlebologie'
            ]
            
            if any(ind in data_sample for ind in zusatz_indicators):
                zusatz_dfs.append(df)
            else:
                facharzt_dfs.append(df)
        else:
            # Fallback: check data for specialties
            facharzt_keywords = ['allgemeinmedizin', 'anästhesiologie', 'arbeitsmedizin']
            zusatz_keywords = ['akupunktur', 'laboratorium', 'andrologie', 'kinder-']
            
            fach_count = sum(1 for i in range(min(5, len(df))) if any(kw in str(df.iloc[i, 0]).lower() for kw in facharzt_keywords))
            zusatz_count = sum(1 for i in range(min(5, len(df))) if any(kw in str(df.iloc[i, 0]).lower() for kw in zusatz_keywords))
            
            if zusatz_count > fach_count:
                zusatz_dfs.append(df)
            else:
                facharzt_dfs.append(df)

    # Process Facharztbezeichnung
    if facharzt_dfs:
        facharzt = merge_headers_and_clean(facharzt_dfs)
        if facharzt is not None and not facharzt.empty:
            # Filter out rows that look like headers
            filtered_rows = []
            for idx, row in facharzt.iterrows():
                row_vals = row.tolist()
                # Skip if this row looks like a header
                if not _is_header_like(row_vals):
                    first_col = str(row_vals[0]).lower() if row_vals[0] else ""
                    if first_col not in ['facharztbezeichnung', 'bezirksärztekammer', 'nw', 'nb', 'sb', 'sw', 'summe', '']:
                        filtered_rows.append(idx)
            
            facharzt = facharzt.loc[filtered_rows].reset_index(drop=True)
            
            # Enforce standard header
            expected_cols = ["Facharztbezeichnung", "NW", "NB", "SB", "SW", "Summe"]
            current_cols = list(facharzt.columns)
            new_cols = []
            for i, _ in enumerate(current_cols):
                if i < len(expected_cols):
                    new_cols.append(expected_cols[i])
                else:
                    new_cols.append(current_cols[i])
            facharzt.columns = new_cols
            
            out_path = outdir / f"facharztbezeichnung_{year}.csv"
            facharzt.to_csv(out_path, index=False, encoding='utf-8-sig')
            print(f"Wrote {out_path} ({len(facharzt)} rows)")
    else:
        print("Warning: No Facharzt tables extracted")

    # Process Zusatzbezeichnung
    if zusatz_dfs:
        zusatz = merge_headers_and_clean(zusatz_dfs)
        if zusatz is not None and not zusatz.empty:
            # Enforce standard header
            expected_cols = ["Zusatzbezeichnung", "NW", "NB", "SB", "SW", "Summe"]
            current_cols = list(zusatz.columns)
            new_cols = []
            for i, _ in enumerate(current_cols):
                if i < len(expected_cols):
                    new_cols.append(expected_cols[i])
                else:
                    new_cols.append(current_cols[i])
            zusatz.columns = new_cols
            
            out_path = outdir / f"zusatzbezeichnung_{year}.csv"
            zusatz.to_csv(out_path, index=False, encoding='utf-8-sig')
            print(f"Wrote {out_path} ({len(zusatz)} rows)")
    else:
        print("Warning: No Zusatz tables extracted")

    print("\nDone.")


if __name__ == "__main__":
    main()
