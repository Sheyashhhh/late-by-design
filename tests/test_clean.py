import sys
from pathlib import Path
import pandas as pd, pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import analyse, clean


@pytest.mark.parametrize("text, want", [("31/12/2016", "2016-12-31"), ("2026-12-31", "2026-12-31"), ("31/12/40", "2040-12-31"), ("Exempt under Section 43", None), ("", None)])
def test_dates(text, want):
    got = clean.date(text)
    assert pd.isna(got) if want is None else got == pd.Timestamp(want)


@pytest.mark.parametrize("text, want", [("Amber / Red", 4), ("AMBER", 3), ("amber-green", 2), ("Exempt under Section 26", None), ("NA", None)])
def test_ratings(text, want):
    assert clean.rating(text) == want


def test_sideways_and_upright_files_read_the_same(tmp_path):
    table = [["Project Name", "Department", "IPA RAG rating", "Project - End Date"], ["Crossrail", "DFT", "Red", "31/12/2018"], ["HS2", "DFT", "Amber", "31/12/2033"]]
    for name, rows in (("up.csv", table), ("side.csv", list(zip(*table)))):
        (tmp_path / name).write_text("\n".join(",".join(r) for r in rows))
    assert clean.rows_of(tmp_path / "up.csv") == clean.rows_of(tmp_path / "side.csv") == table


def test_same_project_under_two_names():
    assert clean.key("The Local Land Charges (LLC) Programme") == clean.key("Local Land Charges Project")


def test_slip_needs_consecutive_reports():
    d = pd.DataFrame({"key": ["a"] * 3, "year": [2015, 2016, 2018], "end": pd.to_datetime(["2020-01-01", "2021-01-01", "2025-01-01"]),
                      "start": pd.Timestamp("2010-01-01"), "rating": [3, 4, 5]})
    p = analyse.pairs(d)
    assert list(p.slip) == [366] and list(p.year) == [2015]
