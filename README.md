# APWA Northern Nevada jobs board

Collects public works / engineering / project management / inspection job postings
from Northern Nevada agencies and builds one searchable page (`docs/index.html`)
to embed in the APWA Square Online site.

- **Automated:** City of Reno, City of Sparks, Washoe County, Storey County, Carson City
  (NEOGOV), State of Nevada incl. NDOT / State Public Works / NDEP (NEOGOV), TMWA, City of Fernley,
  Washoe County School District (PowerSchool ATS).
- **Manual (`manual.json`):** RTC Washoe, TRFMA, TRI-GID, City of Fallon. Add an entry with
  agency, title, url, optional closes, location and expires (YYYY-MM-DD):
  `{"agency": "RTC Washoe", "title": "Engineer II", "url": "https://...", "closes": "01/31/2027", "expires": "2027-01-31"}`.
  **Submit a job** on the page writes an email to the chapter with these questions.
- **Run:** `python jobs.py` (Python 3.9+, standard library only). The GitHub Action runs it daily at 7am Pacific
  (PST; 8am PDT) and publishes however many postings match. If some sources fail to load, it carries over cached
  postings from `docs/jobs.json` for those agencies (for 14 days at most, `CARRY_DAYS`) and opens a partial-refresh warning
  issue, which closes by itself after a complete refresh. A site that answers with a page the script cannot read, for
  example after a redesign, counts as failed and is named in the issue; if all scraped sources
  fail or return zero postings, it keeps the last page and opens a failure issue. Re-running the workflow from the
  Actions tab usually fixes a timeout.
- **Tuning:** the keyword filters (INCLUDE / EXCLUDE / TRADE / LEAD / DOMAIN) are at the top of `jobs.py`;
  FAR lists towns outside Northern Nevada (checked against the title and the posting's location).
- **Tests:** `python -m unittest discover -s tests -v` (offline, standard library). The Action runs them first and
  stops without publishing if any fail. When you change a filter, add the job title to the keep/drop lists in
  `tests/test_jobs.py`.
- **Preview the design offline:** `python -c "import json,jobs;open('sample.html','w',encoding='utf8').write(jobs.render(json.load(open('tests/fixtures/jobs.json',encoding='utf8')),'preview'))"`
  then open `sample.html`.
- Listings link back to each agency's official posting; applications happen there.
