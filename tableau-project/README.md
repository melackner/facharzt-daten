# Tableau Project

This repository contains a small, opinionated structure for preparing data for Tableau.

Structure

- `data/raw/` - original raw data files (keep out of git)
- `data/processed/` - cleaned and transformed data ready for Tableau
- `notebooks/` - Python or Jupyter notebooks for data preparation
- `.gitignore` - rules to keep large or sensitive files out of version control

Usage

1. Place original data files in `data/raw/`.
2. Add cleaning/preparation scripts in `notebooks/` and write processed outputs to `data/processed/`.
3. Keep `data/raw/` out of git; commit `data/processed/` only if its size is manageable.

Questions or want a sample notebook? Ask and I can add one.