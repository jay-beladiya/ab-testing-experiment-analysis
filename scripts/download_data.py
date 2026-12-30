"""Download the experiment data into data/ (not committed to git).

Source: the e-commerce landing-page A/B test distributed with Udacity's
Data Analyst Nanodegree project "Analyze A/B Test Results" (ab_data.csv,
294,478 users) plus its companion countries.csv. The files are fetched
from a public GitHub mirror of that course dataset.
"""
import urllib.request
from pathlib import Path

FILES = {
    "ab_data.csv": "https://raw.githubusercontent.com/abhishek-tiwari-nitrr/Analyze-AB-Test-Results/master/ab_data.csv",
    "countries.csv": "https://raw.githubusercontent.com/abhishek-tiwari-nitrr/Analyze-AB-Test-Results/master/countries.csv",
}


def main() -> None:
    data_dir = Path(__file__).resolve().parents[1] / "data"
    data_dir.mkdir(exist_ok=True)
    for name, url in FILES.items():
        dest = data_dir / name
        if dest.exists():
            print(f"already present: {dest}")
            continue
        print(f"downloading {name} ...")
        urllib.request.urlretrieve(url, dest)
        print(f"  -> {dest} ({dest.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
