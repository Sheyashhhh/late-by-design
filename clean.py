"""Fourteen years of UK megaproject returns, in many layouts, into one tidy table.

Some files are sideways, some split by department, dates come in five styles, and ratings are typed by hand.
"""
import csv, io, os, re

csv.field_size_limit(10**8)
from pathlib import Path
import pandas as pd

HERE = Path(__file__).parent
RAW = Path(os.environ.get("GMPP_DATA", HERE / "data")) / "raw"
FIELDS = [("gmpp_id", r"gmpp id"), ("name", r"^project name"), ("dept", r"^department$"), ("category", r"annual report category"),
          ("rating_ipa", r"(ipa|mpa).*(rag|delivery confidence)|^(rag|delivery confidence)"), ("rating_sro", r"sro delivery confidence"),
          ("start", r"start date"), ("end", r"end date"),
          ("cost", r"(whole life cost|budgeted whole life|whole life budget).*(m|bn)?")]
RATINGS = {"green": 1, "amber/green": 2, "amber": 3, "amber/red": 4, "red": 5}


def rows_of(path):
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "cp1252", "latin1"):
        try:
            text = raw.decode(enc); break
        except UnicodeDecodeError:
            pass
    rows = [r for r in csv.reader(io.StringIO(text, newline="")) if any(c.strip() for c in r)]
    head = [c.strip().lower() for c in rows[0]]
    first_col = " ".join(r[0].strip().lower() for r in rows)
    if "department" not in head and re.search(r"project.*end date", first_col, re.S):  # sideways: one project per column
        width = max(map(len, rows))
        rows = [list(t) for t in zip(*[r + [""] * (width - len(r)) for r in rows])]
    return rows


def rating(text):
    t = re.sub(r"\s*[/-]\s*", "/", (text or "").strip().lower())
    return RATINGS.get(t)


def date(text):
    t = (text or "").strip().split(" ")[0]
    if re.match(r"\d{4}-\d\d-\d\d", t):
        return pd.to_datetime(t[:10], errors="coerce")
    for fmt in ("%d/%m/%Y", "%d/%m/%y", "%d-%b-%y", "%d-%b-%Y", "%d.%m.%Y"):
        d = pd.to_datetime(t, format=fmt, errors="coerce")
        if pd.notna(d):
            return d
    return pd.NaT


def money(text):
    t = re.sub(r"[^\d.\-]", "", text or "")
    return float(t) if re.fullmatch(r"-?\d+(\.\d+)?", t) else None


def key(name):
    """Project names drift between years: brackets come and go, 'Programme' becomes 'Project'."""
    n = re.sub(r"\(.*?\)", " ", name.lower()).replace("&", " and ")
    n = re.sub(r"\b(the|programme|program|project|projects|phase)\b", " ", n)
    return re.sub(r"[^a-z0-9]+", "", n)


def year_of(fname):
    if "2025-26" in fname:
        return 2026
    y = [int(x) for x in re.findall(r"20\d\d", fname.split("__")[0])]
    return max(y) if y else 2014


def load():
    out = []
    for f in sorted(RAW.glob("*.csv")):
        rows = rows_of(f)
        head = [re.sub(r"\s+", " ", c).strip().lower() for c in rows[0]]
        where = {}
        for field, pat in FIELDS:
            hits = [i for i, h in enumerate(head) if re.search(pat, h) and "narrative" not in h and "commentary" not in h]
            if hits:
                where[field] = hits[0]
        if "name" not in where or "end" not in where:
            print("skipped", f.name, head[:4]); continue
        for r in rows[1:]:
            g = lambda k: r[where[k]].strip() if k in where and where[k] < len(r) else ""
            if g("name"):
                out.append(dict(year=year_of(f.name), file=f.name, gmpp_id=g("gmpp_id"), name=g("name"), key=key(g("name")), dept=g("dept").upper(),
                                category=g("category"), rating=rating(g("rating_ipa")) or rating(g("rating_sro")), end_raw=g("end"),
                                start=date(g("start")), end=date(g("end")), cost=money(g("cost"))))
    df = pd.DataFrame(out)
    # Annual report and department files repeat each other; keep the fullest row for each project and year.
    df["filled"] = df[["rating", "end", "cost"]].notna().sum(axis=1)
    return df.sort_values("filled", ascending=False).drop_duplicates(["key", "year"]).drop(columns="filled").sort_values(["key", "year"]).reset_index(drop=True)


if __name__ == "__main__":
    d = load()
    print(d.groupby("year").agg(n=("key", "size"), rated=("rating", "count"), dated=("end", "count"), costed=("cost", "count")))
    print("unparsed end dates:", d[d.end.isna() & (d.end_raw != "")].end_raw.str[:40].value_counts().head(12).to_dict())
    print("projects", d.key.nunique(), "seen twice or more", (d.groupby("key").size() > 1).sum())
    d.to_csv(RAW.parent / "tidy.csv", index=False)
