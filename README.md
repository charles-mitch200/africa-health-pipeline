# Africa Health Data Pipeline

Extracts a large public health dataset (429,000+ rows), filters it to Africa (95,000+ rows), cleans and validates it,
and catalogues it in a SQLite database with a data quality report.

**Steps:** download, clean (negative daily counts treated as missing), split into `countries` and `daily` tables,
check for duplicates, load with an index and a `catalogue` table, then query with SQL.

**Outputs:** [quality report](output/quality_report.md), [top death rates](output/top_death_rates.csv),
and `output/africa_health.db` (created when you run it).

**Run:** `pip install -r requirements.txt` then `python pipeline.py`

**Data:** Our World in Data COVID-19 dataset (CC BY 4.0). Reported deaths undercount true deaths and
testing and reporting differ widely between countries, so rankings need caution.
