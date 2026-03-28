Put your data preparation notebooks or scripts here.

Recommended workflow:

- Create a notebook to read files from `../data/raw/`, clean and transform them.
- Write cleaned outputs to `../data/processed/` as CSV or Parquet for Tableau.
- Keep large intermediate files out of the repository; commit notebooks and small sample outputs.

Want a starter notebook? I can add an example `prepare_data.ipynb` or a small `prepare_data.py`.