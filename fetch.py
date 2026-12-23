"""Find and download every published GMPP return on GOV.UK. Skips files already here."""
from concurrent.futures import ThreadPoolExecutor
import requests
from clean import RAW

SITE = "https://www.gov.uk/api/content"


def csvs(path):
    r = requests.get(SITE + path, timeout=30)
    files = r.json()["details"].get("attachments", []) if r.ok else []
    return [(path.split("/")[-1], a["url"]) for a in files if str(a.get("url", "")).lower().endswith(".csv")][:3]


def save(job):
    page, url = job
    out = RAW / f"{page}__{url.split('/')[-1]}"
    if not out.exists():
        r = requests.get(url, timeout=60)
        r.raise_for_status()
        out.write_bytes(r.content)


if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    pages = [d["base_path"] for d in requests.get(SITE + "/government/collections/major-projects-data", timeout=30).json()["links"]["documents"]]
    pages += [f"/government/publications/infrastructure-and-projects-authority-annual-report-{y}" for y in range(2016, 2025)]
    with ThreadPoolExecutor(6) as ex:
        jobs = [j for found in ex.map(csvs, dict.fromkeys(pages)) for j in found]
        list(ex.map(save, jobs))
    print(len(jobs), "files")
