"""Download, clean, validate and catalogue African COVID-19 data into SQLite."""
import sqlite3
from pathlib import Path
import pandas as pd

URL = "https://raw.githubusercontent.com/owid/covid-19-data/master/public/data/owid-covid-data.csv"
RAW = Path("data/owid-covid-data.csv")
DB = Path("output/africa_health.db")

DAILY = ["new_cases", "new_deaths"]
CUMULATIVE = ["total_cases", "total_deaths", "people_fully_vaccinated_per_hundred"]
COUNTRY = ["population", "population_density", "median_age", "gdp_per_capita", "human_development_index"]


def extract():
    if not RAW.exists():
        RAW.parent.mkdir(exist_ok=True)
        pd.read_csv(URL).to_csv(RAW, index=False)
    return pd.read_csv(RAW, parse_dates=["date"])


def transform(raw):
    df = raw[raw.continent == "Africa"].rename(columns={"location": "country"})
    df = df.sort_values(["iso_code", "date"])
    countries = df.groupby("iso_code")[["country"] + COUNTRY].first().reset_index()
    daily = df[["iso_code", "date"] + DAILY + CUMULATIVE].copy()
    # Negative counts are reporting corrections: treat as missing, not as real values
    for col in DAILY:
        daily.loc[daily[col] < 0, col] = None
    daily["date"] = daily.date.dt.strftime("%Y-%m-%d")
    return countries, daily


def quality_report(raw, countries, daily):
    africa = raw[raw.continent == "Africa"]
    lines = ["# Data quality report", "",
             f"- Raw rows: {len(raw):,}", f"- African rows: {len(daily):,}",
             f"- Countries and territories: {len(countries)}",
             f"- Date range: {daily.date.min()} to {daily.date.max()}",
             f"- Negative daily values set to missing: {int((africa[DAILY] < 0).sum().sum())}",
             "", "| Column | Missing (%) |", "|---|---|"]
    lines += [f"| {c} | {daily[c].isna().mean() * 100:.1f} |" for c in DAILY + CUMULATIVE]
    lines += [f"| {c} | {countries[c].isna().mean() * 100:.1f} |" for c in COUNTRY]
    return "\n".join(lines) + "\n"


def load(countries, daily):
    assert countries.iso_code.is_unique, "duplicate country codes"
    assert not daily.duplicated(["iso_code", "date"]).any(), "duplicate country-date rows"
    DB.parent.mkdir(exist_ok=True)
    with sqlite3.connect(DB) as con:
        countries.to_sql("countries", con, if_exists="replace", index=False)
        daily.to_sql("daily", con, if_exists="replace", index=False)
        con.execute("CREATE UNIQUE INDEX IF NOT EXISTS ix_daily ON daily (iso_code, date)")
        catalogue = pd.DataFrame(
            [(t, len(d), ", ".join(d.columns), URL) for t, d in [("countries", countries), ("daily", daily)]],
            columns=["table_name", "rows", "columns", "source"])
        catalogue.to_sql("catalogue", con, if_exists="replace", index=False)


if __name__ == "__main__":
    raw = extract()
    countries, daily = transform(raw)
    load(countries, daily)
    Path("output/quality_report.md").write_text(quality_report(raw, countries, daily))
    with sqlite3.connect(DB) as con:
        top = pd.read_sql("""SELECT c.country, ROUND(MAX(d.total_deaths) * 100000.0 / c.population, 1) AS deaths_per_100k
                             FROM daily d JOIN countries c USING (iso_code)
                             GROUP BY d.iso_code ORDER BY deaths_per_100k DESC LIMIT 10""", con)
    top.to_csv("output/top_death_rates.csv", index=False)
    print(top.to_string(index=False))
