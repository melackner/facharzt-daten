import csv
import io
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

import pytest


FACHARZT_CSV = """\
year,original_name,canonical_name,chamber,count,source_file
2019,Allgemeinmedizin,Allgemeinmedizin,NW,70,facharztbezeichnung19.csv
2019,Anästhesiologie,Anästhesiologie,NW,42,facharztbezeichnung19.csv
2020,Allgemeinmedizin,Allgemeinmedizin,NW,72,facharztbezeichnung20.csv
2024,Allgemeinmedizin,Allgemeinmedizin,NW,75,facharztbezeichnung24.csv
2023,Allgemeinmedizin,Allgemeinmedizin,NW,73,facharztbezeichnung23.csv
"""

ZUSATZ_CSV = """\
year,Zusatzbezeichnung,chamber,count,source_file
2019,Akupunktur,NW,21,zusatzbezeichnung19.csv
2024,Akupunktur,NW,25,zusatzbezeichnung24.csv
2023,Akupunktur,NW,24,zusatzbezeichnung23.csv
"""


def write_csv(tmp_path, name, content):
    p = tmp_path / name
    p.write_text(content, encoding="utf-8")
    return p


def test_load_facharzt_data_returns_correct_rows(tmp_path, monkeypatch):
    from build_site import load_facharzt_data
    csv_path = write_csv(tmp_path, "facharzt.csv", FACHARZT_CSV)
    rows = load_facharzt_data(csv_path)
    assert len(rows) == 5
    first = rows[0]
    assert first["year"] == 2019
    assert first["name"] == "Allgemeinmedizin"
    assert first["chamber"] == "NW"
    assert first["count"] == 70


def test_load_facharzt_data_count_is_int(tmp_path):
    from build_site import load_facharzt_data
    csv_path = write_csv(tmp_path, "facharzt.csv", FACHARZT_CSV)
    rows = load_facharzt_data(csv_path)
    assert all(isinstance(r["count"], int) for r in rows)


def test_load_zusatz_data_returns_correct_rows(tmp_path):
    from build_site import load_zusatz_data
    csv_path = write_csv(tmp_path, "zusatz.csv", ZUSATZ_CSV)
    rows = load_zusatz_data(csv_path)
    assert len(rows) == 3
    assert rows[0]["name"] == "Akupunktur"
    assert rows[0]["year"] == 2019
    assert rows[0]["count"] == 21


def test_load_facharzt_data_handles_special_chars(tmp_path):
    content = (
        "year,original_name,canonical_name,chamber,count,source_file\n"
        '2024,"Sprach-, Stimm- und kindliche Hörstörungen",'
        '"Sprach-, Stimm- und kindliche Hörstörungen",NW,1,x.csv\n'
    )
    from build_site import load_facharzt_data
    csv_path = write_csv(tmp_path, "facharzt.csv", content)
    rows = load_facharzt_data(csv_path)
    assert rows[0]["name"] == "Sprach-, Stimm- und kindliche Hörstörungen"


def _facharzt_rows():
    return [
        {"year": 2019, "name": "Allgemeinmedizin", "chamber": "NW", "count": 70},
        {"year": 2020, "name": "Allgemeinmedizin", "chamber": "NW", "count": 72},
        {"year": 2021, "name": "Allgemeinmedizin", "chamber": "NW", "count": 68},
        {"year": 2022, "name": "Allgemeinmedizin", "chamber": "NW", "count": 69},
        {"year": 2023, "name": "Allgemeinmedizin", "chamber": "NW", "count": 73},
        {"year": 2024, "name": "Allgemeinmedizin", "chamber": "NW", "count": 75},
        {"year": 2019, "name": "Anästhesiologie", "chamber": "NW", "count": 42},
        {"year": 2024, "name": "Anästhesiologie", "chamber": "NW", "count": 40},
        {"year": 2023, "name": "Anästhesiologie", "chamber": "NW", "count": 41},
    ]


def test_build_series_produces_one_entry_per_name_chamber(monkeypatch):
    import build_site
    monkeypatch.setattr(build_site, "YEARS", [2019, 2020, 2021, 2022, 2023, 2024])
    from build_site import build_series
    result = build_series(_facharzt_rows())
    keys = [(r["name"], r["chamber"]) for r in result]
    assert ("Allgemeinmedizin", "NW") in keys
    assert ("Anästhesiologie", "NW") in keys
    assert len(result) == 2


def test_build_series_counts_dict_has_all_years(monkeypatch):
    import build_site
    monkeypatch.setattr(build_site, "YEARS", [2019, 2020, 2021, 2022, 2023, 2024])
    from build_site import build_series
    result = build_series(_facharzt_rows())
    allg = next(r for r in result if r["name"] == "Allgemeinmedizin")
    assert allg["counts"] == {
        "2019": 70, "2020": 72, "2021": 68, "2022": 69, "2023": 73, "2024": 75
    }


def test_build_series_trend_up(monkeypatch):
    import build_site
    monkeypatch.setattr(build_site, "YEARS", [2019, 2020, 2021, 2022, 2023, 2024])
    from build_site import build_series
    result = build_series(_facharzt_rows())
    allg = next(r for r in result if r["name"] == "Allgemeinmedizin")
    assert allg["trend"] == "up"


def test_build_series_trend_down(monkeypatch):
    import build_site
    monkeypatch.setattr(build_site, "YEARS", [2019, 2020, 2021, 2022, 2023, 2024])
    from build_site import build_series
    result = build_series(_facharzt_rows())
    an = next(r for r in result if r["name"] == "Anästhesiologie")
    assert an["trend"] == "down"


def test_build_series_missing_year_defaults_to_zero(monkeypatch):
    import build_site
    monkeypatch.setattr(build_site, "YEARS", [2019, 2020, 2021, 2022, 2023, 2024])
    from build_site import build_series
    result = build_series(_facharzt_rows())
    an = next(r for r in result if r["name"] == "Anästhesiologie")
    assert an["counts"]["2020"] == 0
    assert an["counts"]["2021"] == 0
    assert an["counts"]["2022"] == 0


def test_build_series_total_is_latest_year_count(monkeypatch):
    import build_site
    monkeypatch.setattr(build_site, "YEARS", [2019, 2020, 2021, 2022, 2023, 2024])
    from build_site import build_series
    result = build_series(_facharzt_rows())
    allg = next(r for r in result if r["name"] == "Allgemeinmedizin")
    assert allg["total"] == 75


def test_build_payload_structure(monkeypatch):
    import build_site
    monkeypatch.setattr(build_site, "YEARS", [2019, 2020, 2021, 2022, 2023, 2024])
    monkeypatch.setattr(build_site, "CHAMBERS", ["NW", "SW", "NB", "SB"])
    from build_site import build_payload
    payload = build_payload(_facharzt_rows(), [])
    assert set(payload.keys()) == {"facharzt", "zusatz", "years", "chambers"}
    assert payload["years"] == [2019, 2020, 2021, 2022, 2023, 2024]
    assert payload["chambers"] == ["NW", "SW", "NB", "SB"]
    assert isinstance(payload["facharzt"], list)
    assert isinstance(payload["zusatz"], list)


def test_bundle_js_strips_export_keyword(tmp_path):
    from build_site import bundle_js
    js1 = tmp_path / "a.js"
    js2 = tmp_path / "b.js"
    js1.write_text("export function foo() { return 1; }\n", encoding="utf-8")
    js2.write_text("export function bar() { return 2; }\n", encoding="utf-8")
    result = bundle_js([js1, js2])
    assert "export " not in result
    assert "function foo()" in result
    assert "function bar()" in result


def test_build_site_html_replaces_data_placeholder(tmp_path):
    from build_site import build_site_html
    template = tmp_path / "template.html"
    template.write_text(
        "<html><script>const DATA = __DATA__;</script><script>__JS__</script></html>",
        encoding="utf-8",
    )
    output = tmp_path / "index.html"
    payload = {"facharzt": [], "zusatz": [], "years": [2024], "chambers": ["NW"]}
    build_site_html(payload, "function init(){}", template, output)
    content = output.read_text(encoding="utf-8")
    assert "__DATA__" not in content
    assert "__JS__" not in content
    assert '"years": [2024]' in content
    assert "function init(){}" in content


def test_build_site_html_creates_output_dir(tmp_path):
    from build_site import build_site_html
    template = tmp_path / "template.html"
    template.write_text(
        "<html><script>const DATA = __DATA__;</script><script>__JS__</script></html>",
        encoding="utf-8",
    )
    output = tmp_path / "subdir" / "index.html"
    build_site_html({}, "// js", template, output)
    assert output.exists()


def test_build_site_html_embeds_valid_json(tmp_path):
    import json as jsonlib
    from build_site import build_site_html
    template = tmp_path / "template.html"
    template.write_text(
        "<script>const DATA = __DATA__;</script><script>__JS__</script>",
        encoding="utf-8",
    )
    output = tmp_path / "index.html"
    payload = {"facharzt": [{"name": "Müller & Söhne", "chamber": "NW"}], "zusatz": [], "years": [], "chambers": []}
    build_site_html(payload, "", template, output)
    content = output.read_text(encoding="utf-8")
    import re
    m = re.search(r'const DATA = (.+?);', content, re.DOTALL)
    assert m is not None
    parsed = jsonlib.loads(m.group(1))
    assert parsed["facharzt"][0]["name"] == "Müller & Söhne"


def test_full_build_produces_valid_html(tmp_path, monkeypatch):
    """End-to-end: build_site_html produces an HTML file with embedded data."""
    import json as jsonlib
    import re as relib
    from build_site import build_site_html

    template = tmp_path / "template.html"
    template.write_text(
        "<!DOCTYPE html><html><script>const DATA = __DATA__;</script>"
        "<script>__JS__</script></html>",
        encoding="utf-8",
    )
    output = tmp_path / "index.html"
    payload = {
        "facharzt": [{"name": "Test", "chamber": "NW", "counts": {"2024": 5}, "total": 5, "trend": "up"}],
        "zusatz": [],
        "years": [2024],
        "chambers": ["NW"],
    }
    build_site_html(payload, "function init(){}", template, output)

    content = output.read_text(encoding="utf-8")
    assert "<!DOCTYPE html>" in content
    m = relib.search(r'const DATA = (.+?);', content, relib.DOTALL)
    assert m is not None
    data = jsonlib.loads(m.group(1))
    assert data["facharzt"][0]["name"] == "Test"
    assert data["chambers"] == ["NW"]
    assert "function init(){}" in content
