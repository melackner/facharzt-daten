"""Batch extractor: combine facharzt and zusatz tables from multiple PDFs into two master CSVs.

Usage:
  python notebooks/extract_batch.py --pdf-list "tb2019.pdf.pdf,tb2020.pdf.pdf,tb2021.pdf.pdf,tb2022.pdf.pdf" --outdir data/processed

Extracts tables from reduced PDFs and combines by type (facharzt vs zusatz).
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
    parser = argparse.ArgumentParser(description="Batch extract and combine Facharzt and Zusatz tables from multiple PDFs")
    parser.add_argument("--pdf-list", help="Comma-separated list of PDF file names or paths (e.g. 'tb2019.pdf.pdf,tb2020.pdf.pdf')", required=True)
    parser.add_argument("--pdf-dir", help="Directory containing PDFs (default: data/raw)", default="data/raw")
    parser.add_argument("--outdir", help="Output folder for CSVs (default: data/processed)", default="data/processed")
    return parser.parse_args()


def extract_from_pdf_pages(pdf_path: Path, page_indices=None):
    """Extract tables from given page indices, or all pages if not specified."""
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
        pages_to_extract = page_indices if page_indices else range(len(pdf.pages))
        for i in pages_to_extract:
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
                dfs.append((df, i))  # track which page it came from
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


def detect_table_type(df):
    """Guess if table is Facharzt or Zusatz based on first column content."""
    if len(df) == 0:
        return None
    first_col = df.iloc[:, 0].astype(str).str.lower()
    # Check for keywords
    if any('facharzt' in str(v) for v in first_col.head(3)):
        return 'facharzt'
    if any(word in str(first_col.iloc[0]) for word in ['ärztlich', 'akupunktur', 'allergologie']):
        return 'zusatz'
    return None


def merge_headers_and_clean(df_list):
    """Merge multi-row headers and clean a list of DataFrames."""
    if not df_list:
        return None
    
    combined = pd.concat([df for df, _ in df_list], ignore_index=True)
    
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
    
    # Parse PDF list
    pdf_list_str = args.pdf_list.split(',')
    pdf_dir = Path(args.pdf_dir)
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    # Resolve PDF paths
    matched_pdfs = []
    for pdf_name in pdf_list_str:
        pdf_name = pdf_name.strip()
        # If it's a relative path, look in pdf_dir
        if '/' not in pdf_name and '\\' not in pdf_name:
            pdf_path = pdf_dir / pdf_name
        else:
            pdf_path = Path(pdf_name)
        
        if pdf_path.exists():
            matched_pdfs.append(pdf_path)
        else:
            print(f"Warning: PDF not found: {pdf_path}")

    if not matched_pdfs:
        print("No PDFs found.")
        sys.exit(1)

    print(f"Found {len(matched_pdfs)} PDF(s): {[p.name for p in matched_pdfs]}\n")

    facharzt_tables = []
    zusatz_tables = []

    for pdf_file in tqdm(matched_pdfs, desc="Processing"):
        try:
            # Extract all tables from all pages (PDFs are reduced to necessary pages)
            df_list = extract_from_pdf_pages(pdf_file)
            
            for df, page_idx in df_list:
                # Try to identify table type
                ttype = detect_table_type(df)
                
                if ttype == 'facharzt':
                    facharzt_tables.append((df, page_idx))
                elif ttype == 'zusatz':
                    zusatz_tables.append((df, page_idx))
                else:
                    # Heuristic: if it looks like it could be either, check column count
                    # Facharzt/Zusatz typically have 5-6 columns (name + 4 regions + sum)
                    if len(df.columns) >= 5:
                        # Try to guess by examining first data row
                        if len(df) > 0:
                            first_val = str(df.iloc[0, 0]).lower()
                            if any(x in first_val for x in ['facharzt', 'beruf', 'specialist']):
                                facharzt_tables.append((df, page_idx))
                            else:
                                zusatz_tables.append((df, page_idx))
        except Exception as e:
            print(f"Error processing {pdf_file.name}: {e}")
            continue

    # Merge and write Facharzt
    if facharzt_tables:
        print(f"\nMerging {len(facharzt_tables)} Facharzt table(s)...")
        facharzt = merge_headers_and_clean(facharzt_tables)
        if facharzt is not None and not facharzt.empty:
            # Filter out rows that look like headers (e.g., repeated headers from different PDFs)
            filtered_rows = []
            for idx, row in facharzt.iterrows():
                row_vals = row.tolist()
                # Skip if this row looks like a header
                if not _is_header_like(row_vals):
                    # Also skip rows where the first column contains only special chars or is a known header name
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
            
            out_path = outdir / "facharztbezeichnung_all.csv"
            facharzt.to_csv(out_path, index=False, encoding='utf-8-sig')
            print(f"Wrote {out_path} ({len(facharzt)} rows)")

    # Merge and write Zusatz
    if zusatz_tables:
        print(f"\nMerging {len(zusatz_tables)} Zusatz table(s)...")
        zusatz = merge_headers_and_clean(zusatz_tables)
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
            
            out_path = outdir / "zusatzbezeichnung_all.csv"
            zusatz.to_csv(out_path, index=False, encoding='utf-8-sig')
            print(f"Wrote {out_path} ({len(zusatz)} rows)")

    print("\nDone.")


if __name__ == "__main__":
    main()
