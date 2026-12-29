"""Collect public-works / engineering job postings from NEOGOV agency pages
and write an embeddable jobs board (jobs.html) plus jobs.json.

Usage: python jobs.py [--all]   (--all disables the filter, for tuning)
"""
import html, json, re, sys, time, urllib.parse, urllib.request, datetime

AGENCIES = {
    "reno": "City of Reno",
    "sparks": "City of Sparks",
    "washoecounty": "Washoe County",
    "carsoncity": "Carson City",
    "storeycounty": "Storey County",
    "nv": "State of Nevada",   # includes NDOT and State Public Works
}
TMWA_URL = "https://jobs.tmwa.com"
WCSD_URL = "https://washoe.atenterprise.powerschool.com"
WCSD_COMPANY_ID = "00004845"
BASE = "https://www.governmentjobs.com"
MAX_PAGES = 80   # 10 postings per page; the State of Nevada alone has ~35 pages
PAGE_DELAY = 1.0  # seconds between NEOGOV page requests; rapid requests from GitHub's servers time out
SITE_URL = "https://apwann.org/"   # APWA Northern Nevada home page, for the back link
PAGE_URL = "https://apwann.org/jobs/"
SUBMIT_URL = "mailto:APWANN.Chair@gmail.com?" + urllib.parse.urlencode({
    "subject": "Job posting for the APWA jobs board",
    "body": "Agency:\r\nJob title:\r\nLink to the posting:\r\nLocation:\r\nSalary (optional):\r\nClosing date:\r\n"},
    quote_via=urllib.parse.quote)
UA = {"User-Agent": "Mozilla/5.0 (APWA jobs board)", "X-Requested-With": "XMLHttpRequest"}
# PowerSchool ATS redirects non-browser User-Agents to unsupported_browser.jsp
WCSD_UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"}

# Include: engineering / public works. Construction only when inspection or CM.
INCLUDE = re.compile(
    r"engineer|public works|surveyor|survey tech|inspector|inspection|"
    r"construction manage|project manage|capital project|traffic|transportation|"
    r"stormwater|storm water|wastewater|water treatment|treatment plant|plant operator|solid waste|recycling|landfill|water (utility|resource|quality|system)|hydrogeolog|hydrolog|"
    r"utilit(y|ies)|street|road|fleet|facilit|maintenance (superintendent|supervisor|manager)|"
    r"\bgis\b|\bcad\b|drafter|planner|plans examiner|code enforcement|environmental|"
    r"right[- ]of[- ]way|asset manage|cip\b|program manager|superintendent", re.I)
# Construction-trade / field-labor titles to drop unless inspection/CM
TRADE = re.compile(
    r"\b(laborer|equipment operator|maintenance worker|operator|mechanic|"
    r"technician|welder|carpenter|painter|electrician|plumber|groundskeeper|"
    r"driver|custodian|aide?|assistant|helper|worker)\b", re.I)
# Titles the chapter has asked to leave off the board, whatever their department.
TITLE_EXCLUDE = re.compile(
    r"auto body|\bpilot\b|commercial vehicle|economist|elevator|"
    r"\bit manager\b|facility supervisor|site facilit(y|ies) coordinator|dispatch supervisor|highway maintenance supervisor|"
    r"human resources|admin services|management analyst|business license|community engagement|"
    r"training officer|program officer", re.I)
KEEP_ANYWAY = re.compile(r"inspect|construction manage|engineer|survey|project manage|treatment|plant operator|\bcad\b|drafter|"
                         r"planner|\bgis\b", re.I)
EXCLUDE = re.compile(
    r"police|investigator|psycholog|health|wildlife|biolog|boiler|apprais|fleet service|agricultur|corrections|correctional|fire\b|firefighter|dispatcher|sheriff|nurse|librar|recreation|"
    r"attorney|clerk|judge|court|social work|juvenile|detention|paramedic|"
    r"community engagement|voluntary demotion|eligib(le|ility) list|interest list", re.I)


# Departments with no public works; their planners and superintendents are for programs and schools.
EXCLUDE_DEPT = re.compile(r"^(DHS|NDE)\b|human services|education|veterans", re.I)

# Parks and Recreation is left out for its programs and aides, not for the people who plan and build parks.
PARKS_KEEP = re.compile(r"planner|engineer|project manage|construction manage|landscape architect", re.I)

INCOMPLETE = []   # sources that failed this run; their last postings are carried over
UNREADABLE = []   # those of them that answered with a page this script does not know: probably redesigned
CARRY_DAYS = 14   # a source that stays down keeps its last postings this long


def unreadable(name):
    print(f"! {name}: the page has no postings this script can read", file=sys.stderr)
    INCOMPLETE.append(name)
    UNREADABLE.append(name)


def fetch(url, tries=4, headers=None):
    """GET a page, retrying briefly on errors (NEOGOV sometimes returns a 500)."""
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, headers=headers or UA)
            return urllib.request.urlopen(req, timeout=45).read().decode("utf8", "replace")
        except Exception:
            if attempt == tries - 1:
                raise
            time.sleep(5 * (attempt + 1))


def clean(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def parse(page_html, slug, name):
    out = []
    starts = list(re.finditer(r'<li class="list-item" data-job-id="(\d+)">', page_html))
    for i, m in enumerate(starts):
        jid = m.group(1)
        end = starts[i + 1].start() if i + 1 < len(starts) else len(page_html)
        body = page_html[m.end():end].split('class="share-container"', 1)[0]
        a = re.search(r'<a [^>]*href="([^"]+)"[^>]*>(.*?)</a>', body, re.S)
        if not a:
            continue
        ul = re.search(r'<ul class="list-meta">(.*?)</ul>', body, re.S)
        meta = re.findall(r"<li[^>]*>(.*?)</li>", ul.group(1) if ul else "", re.S)
        meta = [clean(x) for x in meta if clean(x)]
        location = meta[0] if meta and "$" not in meta[0] and ":" not in meta[0] else ""
        salary = next((x for x in meta if "$" in x), "")
        cat = next((x[9:].strip() for x in meta if x.startswith("Category:")), "")
        dept = next((x[11:].strip() for x in meta if x.startswith("Department:")), "")
        ends = re.search(r'list-entry-ends">(.*?)</span>', body, re.S)
        posted = re.search(r'list-entry-starts"><span>(.*?)</span>', body, re.S)
        out.append({
            "id": jid, "agency": name,
            "title": clean(a.group(2)),
            "url": BASE + a.group(1),
            "salary": salary.replace(" - ", " – "),
            "category": cat, "department": dept, "location": location,
            "closes": clean(ends.group(1)) if ends else "Open until filled",
            "posted": clean(posted.group(1)) if posted else "",
        })
    return out


def collect():
    INCOMPLETE.clear()
    UNREADABLE.clear()
    jobs = []
    for slug, name in AGENCIES.items():
        # Sorting by title keeps pages stable; the default order shifts between
        # requests, so pages overlap and some postings never appear.
        seen = set()
        for page in range(1, MAX_PAGES + 1):
            if page > 1:
                time.sleep(PAGE_DELAY)
            try:
                h = fetch(f"{BASE}/careers/home/index?agency={slug}&page={page}"
                          "&sort=PositionTitle&isDescendingSort=false")
            except Exception as e:
                print(f"! {name} page {page}: {e}", file=sys.stderr)
                INCOMPLETE.append(name)
                break
            found = parse(h, slug, name)
            if slug == "nv":
                for j in found:
                    j["agency"] = state_division(j["department"])
            if not found:
                # A page without postings says so; anything else is a layout this script does not know.
                if (h.strip() or page == 1) and "jobs-not-found" not in h:
                    unreadable(name)
                break
            jobs += [j for j in found if j["id"] not in seen]
            seen.update(j["id"] for j in found)
    return jobs + collect_tmwa() + collect_fernley() + collect_wcsd() + collect_manual()


# State of Nevada postings are labelled by division when the department says which one.
STATE_DIVISIONS = [
    ("transportation", "NDOT"),
    ("environmental protection", "NDEP"),
    ("water resources", "Division of Water Resources"),
    ("state public works", "State Public Works Division"),
]
MANUAL_AGENCIES = ["RTC Washoe", "TRFMA", "TRI-GID", "City of Fallon"]
BOARD_AGENCIES = (["City of Reno", "City of Sparks", "Washoe County", "Carson City", "Storey County", "State of Nevada"]
                  + [name for _, name in STATE_DIVISIONS]
                  + ["TMWA", "City of Fernley", "Washoe County School District"] + MANUAL_AGENCIES)


def state_division(department):
    d = (department or "").lower()
    return next((name for word, name in STATE_DIVISIONS if word in d), "State of Nevada")


LEAD = re.compile(r"director|manager|administrator|superintendent|supervisor|coordinator|chief|deputy", re.I)
DOMAIN = re.compile(
    r"public works|utilit|engineering|transportation|water|sewer|stormwater|street|road|"
    r"fleet|facilit|community development|development services|capital|infrastructure|planning", re.I)


def collect_tmwa():
    """TMWA runs its own job board; rows are plain HTML table cells."""
    out = []
    try:
        h = fetch(TMWA_URL)
    except Exception as e:
        print(f"! TMWA: {e}", file=sys.stderr)
        INCOMPLETE.append("TMWA")
        return out
    for row in re.findall(r"<tr class=\"(?:odd|even)row\">(.*?)</tr>", h, re.S):
        cells = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)
        a = re.search(r'href="([^"]+)"', cells[0]) if cells else None
        if not a or len(cells) < 5:
            continue
        out.append({
            "id": a.group(1).rsplit("/", 1)[-1], "agency": "TMWA",
            "title": clean(cells[0]), "url": a.group(1),
            "salary": clean(cells[1]) + " " + clean(cells[3]),
            "category": "", "department": clean(cells[4]),
            "closes": clean(cells[2]), "posted": "",
        })
    if not out and ("Current Job Openings</div>" not in h or "/x/detail/" in h):
        unreadable("TMWA")
    return out


# Outside Northern Nevada; checked against the title and the posting's location.
FAR = re.compile(
    r"\b(las vegas|henderson|boulder city|indian springs|southern nevada|pahrump|laughlin|mesquite|"
    r"searchlight|beatty|tonopah|panaca|pioche|caliente|elko|carlin|wells|jackpot|ely|eureka|"
    r"winnemucca|orovada|battle mountain)\b", re.I)


def collect_fernley():
    """City of Fernley (CivicEngage) lists jobs on Jobs.aspx."""
    out, seen = [], set()
    try:
        h = fetch("https://www.cityoffernley.org/Jobs.aspx")
    except Exception as e:
        print(f"! Fernley: {e}", file=sys.stderr)
        INCOMPLETE.append("City of Fernley")
        return out
    for href, text in re.findall(r'<a [^>]*href="(/Jobs\.aspx\?[^"]*JobID=[^"]+)"[^>]*>(.*?)</a>', h, re.S):
        title = clean(text)
        href = html.unescape(href)
        if not title or title.startswith("Full Description") or href in seen:
            continue
        seen.add(href)
        out.append({"id": href, "agency": "City of Fernley", "title": title,
                    "url": "https://www.cityoffernley.org" + href, "salary": "",
                    "category": "", "department": "", "closes": "See posting", "posted": ""})
    if not out and ('id="JobContent"' not in h or "JobID=" in h):
        unreadable("City of Fernley")
    return out


def format_open_date(raw, today=None):
    """Turn a MM/DD/YYYY open date into the 'Posted ...' format used by NEOGOV."""
    m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{4})$", (raw or "").strip())
    if not m:
        return ""
    month, day, year = (int(x) for x in m.groups())
    try:
        opened = datetime.date(year, month, day)
    except ValueError:
        return ""
    days = ((today or pacific_today()) - opened).days
    if days < 0:
        return ""
    if days == 0:
        return "Posted today"
    if days == 1:
        return "Posted yesterday"
    if days <= 30:
        return f"Posted {days} days ago"
    return "Posted more than 30 days ago"


WCSD_SKIP_TYPES = {"Certified", "Coaching"}


def collect_wcsd():
    """Washoe County School District (PowerSchool ATS Enterprise) lists jobs in paginated tables."""
    out, seen = [], set()
    for start in range(0, 2000, 100):
        if start > 0:
            time.sleep(PAGE_DELAY)
        try:
            h = fetch(f"{WCSD_URL}/ats/job_board?start_index={start}&COMPANY_ID={WCSD_COMPANY_ID}",
                      headers=WCSD_UA)
        except Exception as e:
            print(f"! Washoe County School District (start={start}): {e}", file=sys.stderr)
            INCOMPLETE.append("Washoe County School District")
            break
        rows = re.findall(r'<tr class="(?:odd|even)">(.*?)</tr>', h, re.S)
        if not rows:
            if start == 0 and "No jobs" not in h:
                unreadable("Washoe County School District")
            break
        new_in_page = 0
        for row in rows:
            cells = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)
            if len(cells) < 9:
                continue
            m = re.search(r"JOB_ID=(\d+)", cells[0])
            if not m:
                continue
            jid = m.group(1)
            if jid in seen:
                continue
            seen.add(jid)
            new_in_page += 1
            app_type = clean(cells[2])
            if app_type in WCSD_SKIP_TYPES:
                continue
            out.append({
                "id": jid,
                "agency": "Washoe County School District",
                "title": clean(cells[4]),
                "url": f"{WCSD_URL}/ats/job_board_form?op=view&JOB_ID={jid}&COMPANY_ID={WCSD_COMPANY_ID}",
                "salary": "",
                "category": app_type,
                "department": clean(cells[6]),
                "location": "",
                "closes": clean(cells[8]) or "Open until filled",
                "posted": format_open_date(clean(cells[7])),
            })
        if new_in_page == 0 or len(rows) < 100:
            break
    return out


def collect_manual():
    """Hand-entered postings (RTC Washoe, TRFMA, TRI-GID, Fallon...) from manual.json."""
    try:
        with open("manual.json", encoding="utf8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return []
    today = pacific_today()
    live = []
    for i, d in enumerate(data, 1):
        missing = [k for k in ("agency", "title", "url") if not str(d.get(k) or "").strip()]
        if missing:
            raise ValueError(f"manual.json entry {i} is missing: {', '.join(missing)}")
        exp_date = None
        if d.get("expires"):
            try:
                exp_date = datetime.date.fromisoformat(str(d["expires"]).strip())
            except ValueError:
                raise ValueError(f"manual.json entry {i}: expires must be YYYY-MM-DD, got {d['expires']!r}") from None
            if exp_date < today:
                continue
        live.append((d, exp_date))
    return [{"id": d["url"], "agency": d["agency"], "title": d["title"], "url": d["url"],
             "salary": d.get("salary") or "", "category": "", "department": d.get("department") or "",
             "location": d.get("location") or "",
             "closes": (d.get("closes") or "").strip() or (exp_date.strftime("%m/%d/%Y") if exp_date else "See posting"),
             "posted": "Added by APWA", "manual": True}
            for d, exp_date in live]


def monitor_trigid():
    """TRI-GID posts announcements as PDFs on a Wix site, so there is nothing to parse.
    Fingerprint the announcement PDFs and the 'currently looking for' banner; when they
    change, write trigid_alert.md (the GitHub Action turns it into an issue)."""
    import hashlib, os
    state_path = os.path.join("state", "trigid.json")
    try:
        page = fetch("https://www.tri-gid.org/employment")
        home = clean(re.sub(r"<script.*?</script>|<style.*?</style>", "", page, flags=re.S))
    except Exception as e:
        print(f"! TRI-GID: {e}", file=sys.stderr)
        return
    banner = re.search(r"TRI-GID is currently looking for ([^.]*)\.", home)
    pdfs, failed = {}, False
    for href, text in re.findall(r'<a [^>]*href="(https://www\.tri-gid\.org/_files/[^"]+\.pdf)"[^>]*>(.*?)</a>', page, re.S):
        label = clean(text)
        if "announcement" in label.lower():
            try:
                pdfs[label] = {"url": href,
                               "sha": hashlib.sha256(urllib.request.urlopen(
                                   urllib.request.Request(href, headers=UA), timeout=30).read()).hexdigest()}
            except Exception as e:
                print(f"! TRI-GID pdf {label}: {e}", file=sys.stderr)
                failed = True
    if failed or not pdfs:
        print("! TRI-GID: incomplete fetch, state not updated", file=sys.stderr)
        return
    new = {"banner": banner.group(1) if banner else "", "pdfs": pdfs}
    try:
        with open(state_path, encoding="utf8") as f:
            old = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        old = None
    os.makedirs("state", exist_ok=True)
    with open(state_path, "w", encoding="utf8") as f:
        json.dump(new, f, indent=2)
    if old is not None and old != new:
        lines = ["TRI-GID changed its employment page.", "",
                 f"Banner now: {new['banner'] or '(none)'}", ""]
        for label, d in pdfs.items():
            if old.get("pdfs", {}).get(label, {}).get("sha") != d["sha"]:
                lines.append(f"- UPDATED: [{label}]({d['url']})")
        lines += ["", "Review it; if it is an engineering, project management or public works role, add it to manual.json.",
                  "Page: https://www.tri-gid.org/employment"]
        with open("trigid_alert.md", "w", encoding="utf8") as f:
            f.write("\n".join(lines))
        print("TRI-GID changed - alert written", file=sys.stderr)   # stdout's first line must stay the posting count


CHECK_DIRECTLY = {
    "RTC Washoe": "https://rtcwashoe.com/news/careers/",
    "TRI-GID": "https://www.tri-gid.org/employment",
    "City of Fallon": "https://www.fallonnevada.gov/resources/job-opportunities/",
    "NDEP": "https://ndep.nv.gov/about/ndep-career-opportunities",
}


def wanted(j):
    if close_days(j.get("closes")) < 0:   # closing date already passed
        return False
    if j.get("manual"):
        return True
    if FAR.search(j["title"] + " " + j.get("location", "")):
        return False
    if TITLE_EXCLUDE.search(j["title"]) or EXCLUDE_DEPT.search(j.get("department") or ""):
        return False
    title_cat = " ".join([j["title"], j.get("category", "")])
    text = " ".join([j["title"], j.get("category", ""), j.get("department", "")])
    if EXCLUDE.search(re.sub(r"recreation", "", text, flags=re.I) if PARKS_KEEP.search(j["title"]) else text):
        return False
    leadership = LEAD.search(j["title"]) and DOMAIN.search(text)
    include_text = text if j.get("agency") == "TMWA" else title_cat
    if not (INCLUDE.search(include_text) or leadership):
        return False
    # "Assistant Director" / "Assistant Manager" are leadership, not trade titles
    if leadership and not TRADE.search(re.sub(r"\bassistant\b", "", j["title"], flags=re.I)):
        return True
    if TRADE.search(j["title"]) and not KEEP_ANYWAY.search(j["title"]):
        return False
    return True


def pacific_now(now=None):
    """The current time shifted to US Pacific time (the Action runs in UTC; no tz database needed)."""
    D = datetime
    now = now or D.datetime.now(D.timezone.utc)
    y = now.year
    mar1, nov1 = D.datetime(y, 3, 1, tzinfo=D.timezone.utc), D.datetime(y, 11, 1, tzinfo=D.timezone.utc)
    dst_start = mar1 + D.timedelta(days=(6 - mar1.weekday()) % 7 + 7, hours=10)  # 2nd Sun Mar, 2am PST
    dst_end = nov1 + D.timedelta(days=(6 - nov1.weekday()) % 7, hours=9)        # 1st Sun Nov, 2am PDT
    offset = -7 if dst_start <= now < dst_end else -8
    return now + D.timedelta(hours=offset)


def pacific_stamp(now=None):
    """Format a time in US Pacific time."""
    return pacific_now(now).strftime("%b %d, %Y %I:%M %p") + " PT"


def pacific_today(now=None):
    """Today's date in US Pacific time (UTC is a day ahead on late-afternoon manual runs)."""
    return pacific_now(now).date()


def safe_url(url):
    """Only allow http(s) links on the page; anything else (javascript:, data:...) becomes '#'."""
    url = (url or "").strip()
    return url if re.match(r"https?://", url, re.I) else "#"


# Agency logos (from each agency's public website or supplied by the chapter), served from docs/logos/.
# Agencies not listed get an initials badge instead.
LOGOS = {
    "City of Reno": "logos/reno.png",
    "City of Sparks": "logos/sparks.png",
    "Washoe County": "logos/washoe.png",
    "Storey County": "logos/storey.png",
    "State of Nevada": "logos/nevada.png",
    "TRFMA": "logos/trfma.png",
    "TRI-GID": "logos/trigid.png",
    # Supplied by the chapter (Dec 2026)
    "Carson City": "logos/carson.png",
    "TMWA": "logos/tmwa.png",
    "City of Fernley": "logos/fernley.png",
    "RTC Washoe": "logos/rtc.png",
    "City of Fallon": "logos/fallon.png",
    "NDOT": "logos/ndot.png",
    "NDEP": "logos/ndep.png",
    "State Public Works Division": "logos/nvpw.png",
    "Division of Water Resources": "logos/ndep.png",   # chapter's choice: DWR uses the NDEP logo
    "Washoe County School District": "logos/wcsd.png",
}

# Department-specific logos, keyed by (agency, word in the NEOGOV "Department:" field).
DEPT_LOGOS = {
    ("Carson City", "public works"): "logos/carson-pw.png",
}

KEEP_UPPER = {"NDOT", "NDEP", "DCNR", "DHHS", "DMV", "DPS", "GIS", "CAD", "CIP", "IT", "HR", "UNR",
              "TMWRF", "TMWA", "RTC", "TRFMA", "SWPPP", "SCADA", "EIT", "PLS",
              "PE", "P.E.", "B&I", "PUC", "NV", "II", "III", "IV", "VI", "VII"}
SMALL = {"of", "and", "the", "for", "to", "in", "at", "on", "or", "a", "an"}


def tidy(text):
    """Turn ALL-CAPS titles (common on the State site) into Title Case, keeping acronyms."""
    if not text or text != text.upper() or not re.search(r"[A-Z]{3}", text):
        return text

    def word(m):
        w = m.group(0)
        if w in KEEP_UPPER:
            return w
        low = w.lower()
        if low in SMALL and m.start() > 0:
            return low
        return low[:1].upper() + low[1:]
    return re.sub(r"[A-Z][A-Z.&']*", word, text)


UNITS = {"annually": "/ yr", "annual": "/ yr", "yearly": "/ yr", "hourly": "/ hr", "monthly": "/ mo", "biweekly": "/ 2 wks"}


def format_salary(raw):
    """'Full-Time – $60,447.60 – $89,324.64 Annually' -> ('$60,448 – $89,325 / yr', 'Full-Time')."""
    amounts = re.findall(r"\$\s?(\d[\d,]*(?:\.\d+)?)", raw or "")
    if not amounts:
        return (raw or "").strip(), ""
    unit_word = re.search(r"\b(annually|annual|yearly|hourly|monthly|biweekly)\b", raw, re.I)
    unit = UNITS[unit_word.group(1).lower()] if unit_word else ""

    def money(a):
        v = float(a.replace(",", ""))
        return f"${v:,.2f}" if unit in ("/ hr", "") and v < 1000 else f"${int(v + 0.5):,}"
    pay = " – ".join(money(a) for a in amounts[:2]) + (f" {unit}" if unit else "")
    kind = re.sub(r"\$\s?\d[\d,]*(?:\.\d+)?|\b(annually|annual|yearly|hourly|monthly|biweekly)\b", "", raw, flags=re.I)
    kind = re.sub(r"\s*[–-]\s*(?=[–-]|$)|^\s*[–-]\s*", "", kind)
    kind = re.sub(r"\s+", " ", kind).strip(" –-")
    return pay, tidy(kind)


def format_posted(raw):
    """('Posted 5 days ago') -> ('5 days ago', True); second value marks postings from the last week."""
    text = (raw or "").strip()
    short = re.sub(r"^Posted\s+", "", text)
    short = re.sub(r"^more than (\d+) days ago$", r"\1+ days ago", short)
    days = re.match(r"(\d+) days? ago$", short)
    new = short in ("today", "yesterday", "1 week ago") or bool(days and int(days.group(1)) <= 7)
    return short, new


def posted_days(raw):
    """Approximate days since posting, for sorting (smaller = newer)."""
    t = (raw or "").lower()
    if not t:
        return 999
    if "today" in t or "added by" in t:
        return 0
    if "yesterday" in t:
        return 1
    m = re.search(r"more than (\d+) days", t)
    if m:
        return int(m.group(1)) + 1
    m = re.search(r"(\d+) (day|week)s? ago", t)
    if m:
        return int(m.group(1)) * (7 if m.group(2) == "week" else 1)
    return 999


def close_days(closes, today=None):
    """Approximate days until a posting closes, for sorting; open-ended postings sort last.
    Negative when a calendar closing date has already passed."""
    t = (closes or "").strip().lower()
    if t == "closes today":
        return 0
    if t == "closes tomorrow":
        return 1
    m = re.match(r"closes in (\d+) (minute|hour|day|week|month)s?$", t)
    if m:
        n, unit = int(m.group(1)), m.group(2)
        return {"minute": 0, "hour": n // 24, "day": n, "week": n * 7, "month": n * 30}[unit]
    m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{2}|\d{4})$", t)
    if m:
        month, day, year = (int(x) for x in m.groups())
        year += 2000 if year < 100 else 0
        today = today or pacific_today()
        try:
            return (datetime.date(year, month, day) - today).days
        except ValueError:
            return 9999
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})$", t)
    if m:
        today = today or pacific_today()
        try:
            return (datetime.date(*(int(x) for x in m.groups())) - today).days
        except ValueError:
            return 9999
    return 9999


def closing_soon(closes, today=None):
    return close_days(closes, today) <= 7


def initials(name):
    """Short badge text for agencies without a logo: an acronym in the name, else word initials."""
    words = [w for w in re.split(r"[\s-]+", name) if w]
    acr = next((w for w in words if len(w) >= 2 and w.isupper()), None)
    if acr:
        return acr[:4]
    return "".join(w[0].upper() for w in words if w.lower() not in SMALL)[:3]


def agency_mark(name, department=""):
    logo = next((path for (agency, word), path in DEPT_LOGOS.items()
                 if agency == name and word in (department or "").lower()), LOGOS.get(name))
    if logo:
        return f'<img class="logo" src="{html.escape(logo)}" alt="" loading="lazy">'
    return f'<span class="badge" aria-hidden="true">{html.escape(initials(name))}</span>'


def group_jobs(jobs):
    """Group duplicate requisitions sharing (agency, tidied title, location, formatted pay, employment kind)."""
    groups = {}
    for j in jobs:
        pay, kind = format_salary(j.get("salary", ""))
        loc = (j.get("location") or "").strip().lower()
        key = (j["agency"], tidy(j["title"]), loc, pay, kind)
        groups.setdefault(key, []).append(j)
    return list(groups.values())


def carry_over(j, today=None):
    """A posting kept from an earlier run because its source failed, with its closing text brought up to date.
    None once it has closed, or when the source has been down for more than CARRY_DAYS."""
    today = today or pacific_today()
    try:
        seen = datetime.date.fromisoformat(str(j.get("seen")))
    except ValueError:
        seen = today
    age = max(0, (today - seen).days)
    if age > CARRY_DAYS:
        return None
    out = {**j, "seen": seen.isoformat()}
    closes = j.get("closes_seen") or j.get("closes") or ""   # "Closes in 3 days" counts from the day it was seen
    if age and re.match(r"closes (today|tomorrow|in \d)", closes, re.I):
        left = close_days(closes) - age
        rough = 6 if "week" in closes else 30 if "month" in closes else 0   # "in 1 week" can be 13 days
        if left + rough < 0:
            return None
        out["closes_seen"] = closes
        out["closes"] = ("See posting" if rough else "Closes today" if left == 0
                         else f"Closes in {left} day{'' if left == 1 else 's'}")
    return out


def merge_incomplete(fresh_jobs, previous_jobs, incomplete_agencies):
    """Carry over previous_jobs per failed agency (expanding State of Nevada to its divisions)."""
    failed = set(incomplete_agencies)
    if "State of Nevada" in failed:
        failed.update(name for _, name in STATE_DIVISIONS)
    if not failed:
        return list(fresh_jobs)
    cached, seen = [], set()
    for j in previous_jobs:
        if j.get("agency") in failed:
            jid = j.get("id")
            if jid is None or jid not in seen:
                cached.append(j)
                if jid is not None:
                    seen.add(jid)
    cached_agencies = {j.get("agency") for j in cached}
    if not cached_agencies:
        return list(fresh_jobs)
    kept_fresh = [j for j in fresh_jobs if j.get("agency") not in cached_agencies]
    fresh_ids = {j.get("id") for j in kept_fresh if j.get("id") is not None}
    return kept_fresh + [j for j in cached if j.get("id") not in fresh_ids]


def format_partial_failure(incomplete_agencies, carried_agencies, unreadable_agencies=()):
    """Build partial_failure.md text accurately reflecting which failed agencies had cached carryover."""
    carried = set(carried_agencies)
    with_cache, without_cache = [], []
    for ag in dict.fromkeys(incomplete_agencies):
        if ag == "State of Nevada":
            targets = ["State of Nevada"] + [name for _, name in STATE_DIVISIONS]
            hit = [t for t in targets if t in carried]
            if hit:
                with_cache.append(f"{ag} ({', '.join(hit)})")
            else:
                without_cache.append(ag)
        elif ag in carried:
            with_cache.append(ag)
        else:
            without_cache.append(ag)
    lines = ["The jobs board partially refreshed."]
    if with_cache:
        lines += ["", "Carried over cached postings for:", *[f"- {x}" for x in with_cache]]
    if without_cache:
        lines += ["", "Failed to load (no cached postings available to carry over):", *[f"- {x}" for x in without_cache]]
    if unreadable_agencies:
        lines += ["", "These answered, but with a page the board cannot read. The site was probably redesigned, and jobs.py needs an update:",
                  *[f"- {x}" for x in dict.fromkeys(unreadable_agencies)]]
    lines += ["", f"Carried-over postings come off the board after {CARRY_DAYS} days.",
              "This issue closes by itself after a complete refresh.",
              "", "Re-running the workflow from the Actions tab usually resolves temporary timeouts."]
    return "\n".join(lines) + "\n"


def render(jobs, updated):
    def sub_html(g):
        depts = list(dict.fromkeys(tidy(x.get("department", "")) for x in g if x.get("department", "").strip()))
        locs = list(dict.fromkeys(x.get("location", "").strip() for x in g if x.get("location", "").strip()))
        bits = depts + ([", ".join(locs)] if locs else [])
        return " · ".join(html.escape(b) for b in bits if b)

    def salary_cell(j):
        pay, kind = format_salary(j["salary"])
        if not pay:
            return "&ndash;"
        return f'<div class="pay">{html.escape(pay)}</div>' + (f'<div class="sub">{html.escape(kind)}</div>' if kind else "")

    def closes_cell(closes, posted_raw):
        posted, _ = format_posted(posted_raw)
        soon = ' class="soon"' if closing_soon(closes) else ""
        return (f'<span{soon}>{html.escape(closes)}</span>'
                + (f'<div class="sub">{html.escape(posted)}</div>' if posted else ""))

    def apply_label(j):   # so a list of links read aloud tells them apart
        return f' aria-label="{html.escape("View & Apply: " + tidy(j["title"]) + ", " + j["agency"])}"'

    def is_new(j):
        return format_posted(j["posted"])[1]

    def render_row(g):
        if len(g) == 1:
            j = g[0]
            return (f'<tr data-new="{posted_days(j["posted"])}" data-close="{close_days(j["closes"])}"><td data-l="Position"><a class="title" href="{html.escape(safe_url(j["url"]))}" target="_blank" rel="noopener">'
                    f'{html.escape(tidy(j["title"]))}</a>{"<span class=\"new\">New</span>" if is_new(j) else ""}'
                    f'<div class="sub">{sub_html(g)}</div></td>'
                    f'<td data-l="Agency" data-a="{html.escape(j["agency"])}"><div class="ag">{agency_mark(j["agency"], j.get("department", ""))}'
                    f'<span>{html.escape(j["agency"])}</span></div></td>'
                    f'<td data-l="Salary">{salary_cell(j)}</td>'
                    f'<td data-l="Closes">{closes_cell(j["closes"], j["posted"])}</td>'
                    f'<td class="act"><a class="apply" href="{html.escape(safe_url(j["url"]))}" target="_blank" rel="noopener"{apply_label(j)}>'
                    f'View &amp; Apply</a></td></tr>')
        primary = min(g, key=lambda x: (
            safe_url(x.get("url")) == "#",
            close_days(x.get("closes", "")),
            posted_days(x.get("posted", "")),
        ))
        newest_days = min(posted_days(x.get("posted", "")) for x in g)
        any_new = any(is_new(x) for x in g)
        dept = next((x.get("department", "") for x in g if x.get("department", "")), "")
        def open_link(idx, x):
            return (f'<a class="open-link" href="{html.escape(safe_url(x["url"]))}" target="_blank" rel="noopener">'
                    f'Opening {idx}</a>')

        links = "".join(open_link(idx, x) for idx, x in enumerate(g, 1))
        return (f'<tr data-new="{newest_days}" data-close="{close_days(primary.get("closes", ""))}" data-count="{len(g)}">'
                f'<td data-l="Position"><a class="title" href="{html.escape(safe_url(primary["url"]))}" target="_blank" rel="noopener">'
                f'{html.escape(tidy(primary["title"]))}</a>'
                f'<span class="multi">{len(g)} openings</span>'
                f'{"<span class=\"new\">New</span>" if any_new else ""}'
                f'<div class="sub">{sub_html(g)}</div>'
                f'<div class="openings">{links}</div></td>'
                f'<td data-l="Agency" data-a="{html.escape(primary["agency"])}"><div class="ag">{agency_mark(primary["agency"], dept)}'
                f'<span>{html.escape(primary["agency"])}</span></div></td>'
                f'<td data-l="Salary">{salary_cell(primary)}</td>'
                f'<td data-l="Closes">{closes_cell(primary.get("closes", ""), primary.get("posted", ""))}</td>'
                f'<td class="act"><a class="apply" href="{html.escape(safe_url(primary["url"]))}" target="_blank" rel="noopener"{apply_label(primary)}>'
                f'View &amp; Apply</a></td></tr>')

    rows = "\n".join(
        render_row(g)
        for g in sorted(group_jobs(jobs), key=lambda g: (g[0]["agency"], tidy(g[0]["title"]), (g[0].get("location") or "").strip().lower())))
    # On phones the rows are stacked, and without these roles a screen reader no longer hears a table.
    rows = rows.replace("<tr ", '<tr role="row" ').replace("<td ", '<td role="cell" ')
    check = " · ".join(f'<a href="{html.escape(safe_url(u))}" target="_blank" rel="noopener">{html.escape(n)}</a>'
                       for n, u in CHECK_DIRECTLY.items())
    names = BOARD_AGENCIES
    back = (f'<a class="back" href="{html.escape(safe_url(SITE_URL))}">&larr; Back to APWA Northern Nevada</a>'
            if SITE_URL else "")
    agencies = "".join(f'<option>{html.escape(n)}</option>' for n in names)
    strip = "".join(f'<li><button type="button" data-a="{html.escape(n)}" aria-pressed="false">{agency_mark(n)}'
                    f'<span>{html.escape(n)}</span></button></li>' for n in names)
    n = len(jobs)
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Northern Nevada Public Works &amp; Engineering Jobs | APWA Northern Nevada</title>
<meta name="description" content="Engineering, inspection, project management and public works openings from Northern Nevada agencies, updated daily.">
<meta property="og:title" content="Northern Nevada Public Works &amp; Engineering Jobs">
<meta property="og:description" content="Openings from Reno, Sparks, Washoe County, Carson City, Storey County, Fernley, the State of Nevada, TMWA and Washoe County School District, updated daily.">
<meta property="og:image" content="{PAGE_URL}northern-nevada-jobs.png"><meta property="og:url" content="{PAGE_URL}">
<meta property="og:type" content="website"><meta name="twitter:card" content="summary_large_image">
<style>
@import url('https://fonts.googleapis.com/css2?family=Averia+Libre&family=Quicksand:wght@600;700&display=swap');
:root{{--ink:#1d1d35;--muted:#55576f;--line:#e4e6ef;--bg:#f5f6fa;--navy:#23307a;--navy-2:#1a245e;--tint:#eef1fb}}
*{{box-sizing:border-box}}
body{{font:15px/1.55 "Averia Libre",Inter,Arial,sans-serif;margin:0;color:var(--ink);background:var(--bg)}}
.wrap{{max-width:1120px;margin:0 auto;padding:24px 20px 40px}}
.hero{{position:relative;overflow:hidden;background:linear-gradient(180deg,#fff 0%,#f5f6fa 100%);border-bottom:1px solid var(--line)}}
.peaks{{position:absolute;left:0;bottom:0;width:100%;height:90px;pointer-events:none;opacity:.8}}
.hero-in{{position:relative;padding-bottom:44px}}
.from-label{{color:var(--muted);font:700 11px Quicksand,sans-serif;letter-spacing:.14em;text-transform:uppercase;margin:4px 0 10px}}
.from{{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:8px}}
.from button{{display:flex;align-items:center;gap:8px;background:rgba(255,255,255,.9);border:1px solid var(--line);cursor:pointer;
  border-radius:999px;padding:4px 12px 4px 5px;font:600 13px Quicksand,sans-serif;color:var(--ink)}}
.from button:hover{{border-color:#b9c2e6;background:#fff}}
.from button[aria-pressed=true]{{border-color:var(--navy);box-shadow:0 0 0 1px var(--navy) inset;background:var(--tint)}}
.from button:focus-visible{{outline:3px solid #8fa3e8;outline-offset:2px}}
.from .logo{{height:32px;max-width:80px}}.from .badge{{min-width:32px;height:32px;font-size:10px;border-radius:999px}}
main.wrap{{padding-top:24px}}
a{{color:var(--navy)}}a:hover{{color:var(--navy-2)}}
a:focus-visible,input:focus-visible,select:focus-visible{{outline:3px solid #8fa3e8;outline-offset:2px}}
.back{{display:inline-block;font:600 14px Quicksand,sans-serif;text-decoration:none;margin-bottom:18px}}
.back:hover{{text-decoration:underline}}
.eyebrow{{color:var(--navy);font:700 12px Quicksand,sans-serif;letter-spacing:.18em;text-transform:uppercase}}
h1{{font:700 32px/1.2 Quicksand,sans-serif;margin:6px 0 8px;color:var(--ink)}}
.intro{{color:var(--muted);margin:0 0 22px;max-width:680px}}
.card{{background:#fff;border:1px solid var(--line);border-radius:14px;box-shadow:0 1px 3px rgba(20,24,60,.05)}}
.bar{{display:flex;gap:10px;flex-wrap:wrap;align-items:center;padding:16px;border-bottom:1px solid var(--line)}}
input,select{{padding:10px 12px;border:1px solid #cfd3e2;border-radius:8px;font:inherit;background:#fff;color:var(--ink)}}
input{{flex:1;min-width:200px}}
.count{{color:var(--muted);font:600 14px Quicksand,sans-serif;margin-left:auto;white-space:nowrap}}
table{{width:100%;border-collapse:collapse}}
th,td{{text-align:left;padding:14px 16px;border-bottom:1px solid var(--line);vertical-align:top}}
tbody tr:last-child td{{border-bottom:0}}
th{{color:var(--muted);font:700 12px Quicksand,sans-serif;text-transform:uppercase;letter-spacing:.08em;background:#fafbfd}}
tbody tr:hover{{background:#f8f9fd}}
.title{{color:var(--ink);font:700 16px/1.35 Quicksand,sans-serif;text-decoration:none}}
.title:hover{{color:var(--navy);text-decoration:underline}}
.sub{{font-size:13px;color:var(--muted);margin-top:2px}}
.act{{text-align:right}}
.pay{{font-variant-numeric:tabular-nums;white-space:nowrap}}
.new{{display:inline-block;margin-left:8px;padding:1px 8px;border-radius:999px;background:#e3f4ea;color:#145c32;
  font:700 11px/1.6 Quicksand,sans-serif;letter-spacing:.04em;vertical-align:2px}}
.multi{{display:inline-block;margin-left:8px;padding:1px 8px;border-radius:999px;background:var(--tint);color:var(--navy);
  font:700 11px/1.6 Quicksand,sans-serif;letter-spacing:.04em;vertical-align:2px}}
.openings{{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}}
.open-link{{display:inline-block;padding:2px 9px;border-radius:999px;border:1px solid #cfd3e2;background:#fafbfd;
  color:var(--navy);font:600 12px/1.5 Quicksand,sans-serif;text-decoration:none}}
.open-link:hover{{border-color:var(--navy);background:var(--tint)}}
.soon{{color:#9a4a00;font-weight:600}}
.ag{{display:flex;align-items:center;gap:10px;line-height:1.3}}
.logo{{height:36px;width:auto;max-width:84px;object-fit:contain;flex:none}}
.badge{{flex:none;display:inline-flex;align-items:center;justify-content:center;min-width:36px;height:36px;padding:0 6px;
  border-radius:8px;background:var(--tint);color:var(--navy);font:700 11px Quicksand,sans-serif;letter-spacing:.04em}}
.apply{{display:inline-block;white-space:nowrap;font:700 14px Quicksand,sans-serif;text-decoration:none;
  color:#fff;background:var(--navy);padding:8px 14px;border-radius:999px}}
.apply:hover{{background:var(--navy-2);color:#fff}}
.sr{{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}}
#none{{padding:24px 16px;margin:0;color:var(--muted)}}
.foot{{font-size:13px;color:var(--muted);margin:18px 2px 0}}
@media(max-width:720px){{
  .wrap{{padding:16px 12px 32px}}h1{{font-size:26px}}.hero-in{{padding-bottom:20px}}
  .from{{flex-wrap:nowrap;overflow-x:auto;padding-bottom:6px;margin-right:-12px;scrollbar-width:thin}}
  .from button{{font-size:12px;padding:3px 10px 3px 4px;white-space:nowrap}}.peaks{{height:60px}}.hero-in{{padding-bottom:34px}}
  thead{{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}}table,tbody,tr,td{{display:block}}
  tr{{padding:14px 16px;border-bottom:1px solid var(--line)}}tbody tr:last-child{{border-bottom:0}}
  td{{border:0;padding:2px 0}}
  td[data-l=Agency],td[data-l=Salary],td[data-l=Closes]{{font-size:14px}}
  td[data-l=Closes]::before{{content:attr(data-l) ": ";color:var(--muted)}}
  td[data-l=Salary] div{{display:inline}}td[data-l=Salary] .sub::before{{content:" · "}}
  td[data-l=Agency]{{margin:6px 0 4px}}
  td[data-l=Closes] .sub{{display:none}}
  .act{{text-align:left;padding-top:10px}}.count{{margin-left:0}}
}}
</style></head><body>
<header class="hero"><svg class="peaks" viewBox="0 0 1200 220" preserveAspectRatio="none" aria-hidden="true">
<path d="M0 210 L140 120 L230 165 L360 60 L470 150 L560 95 L700 180 L820 80 L930 150 L1040 70 L1200 170" fill="none" stroke="#c9d1ee" stroke-width="2"/>
<path d="M0 220 L180 170 L300 200 L450 140 L600 205 L760 150 L900 200 L1060 130 L1200 190" fill="none" stroke="#dde2f4" stroke-width="2"/>
<path d="M360 60 L340 78 M360 60 L382 80 M820 80 L800 98 M820 80 L842 100 M1040 70 L1020 88 M1040 70 L1062 90" stroke="#c9d1ee" stroke-width="2"/>
</svg><div class="wrap hero-in">
{back}<div class="eyebrow">APWA Northern Nevada</div>
<h1>Public Works &amp; Engineering Jobs</h1>
<p class="intro">Engineering, inspection, project management and public works openings from agencies across Northern Nevada, updated daily. Each listing links to the agency's official posting, where you apply. Hiring? <a href="{html.escape(SUBMIT_URL)}">Submit a job</a>.</p>
<div class="from-label">Jobs from</div>
<ul class="from" aria-label="Agencies included">{strip}</ul>
</div></header>
<main class="wrap">
<div class="card">
<div class="bar"><input id="q" type="search" placeholder="Search jobs (e.g. engineer, inspector)" aria-label="Search jobs">
<select id="a" aria-label="Agency"><option value="">All agencies</option>{agencies}</select>
<select id="s" aria-label="Sort"><option value="new">Newest first</option><option value="close">Closing soonest</option><option value="agency">By agency</option></select>
<span class="count" id="count" aria-live="polite">{n} opening{"" if n == 1 else "s"}</span></div>
<table role="table" aria-label="Openings"><thead role="rowgroup"><tr role="row"><th role="columnheader">Position</th><th role="columnheader">Agency</th><th role="columnheader">Salary</th><th role="columnheader">Closes</th><th role="columnheader"><span class="sr">Apply</span></th></tr></thead>
<tbody id="t" role="rowgroup">{rows}</tbody></table>
<p id="none"{"" if n == 0 else ' style="display:none"'}>No matching openings right now.</p>
</div>
<p class="foot">Openings from City of Reno, City of Sparks, Washoe County, Carson City, Storey County, the State of Nevada (incl. NDOT, NDEP, Division of Water Resources and State Public Works Division), TMWA, City of Fernley and Washoe County School District, plus postings the chapter adds for RTC Washoe, TRFMA, TRI-GID and City of Fallon. Updated {html.escape(updated)}.
Listings come from each agency's official job page; apply there.<br>
Also check directly: {check}</p>
</main>
<script>
const q=document.getElementById('q'),a=document.getElementById('a'),c=document.getElementById('count'),rows=[...document.querySelectorAll('#t tr')];
function f(){{let n=0;const s=q.value.toLowerCase();rows.forEach(r=>{{const ok=r.textContent.toLowerCase().includes(s)&&(!a.value||r.children[1].dataset.a===a.value);r.style.display=ok?'':'none';n+=ok?+(r.dataset.count||1):0}});
c.textContent=n+' opening'+(n===1?'':'s');document.getElementById('none').style.display=n?'none':''}}
const pills=[...document.querySelectorAll('.from button')];
function sync(){{pills.forEach(p=>p.setAttribute('aria-pressed',String(p.dataset.a===a.value)))}}
pills.forEach(p=>p.onclick=()=>{{a.value=a.value===p.dataset.a?'':p.dataset.a;sync();f();document.querySelector('.card').scrollIntoView({{behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth',block:'start'}})}});
const tb=document.getElementById('t'),so=document.getElementById('s');rows.forEach((r,i)=>r.dataset.i=i);
function order(){{const k=so.value,n=x=>+x;const key=r=>k==='new'?n(r.dataset.new):k==='close'?n(r.dataset.close):n(r.dataset.i);
[...rows].sort((x,y)=>key(x)-key(y)||n(x.dataset.i)-n(y.dataset.i)).forEach(r=>tb.appendChild(r))}}
so.onchange=order;order();
q.oninput=f;a.onchange=()=>{{sync();f()}};
</script></body></html>"""


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    monitor_trigid()
    allj = collect()
    scraped = [j for j in allj if not j.get("manual")]
    all_sources = set(AGENCIES.values()) | {"TMWA", "City of Fernley", "Washoe County School District"}
    if not scraped or all_sources.issubset(INCOMPLETE):
        print(f"! No postings fetched (incomplete: {', '.join(INCOMPLETE) or 'none'}); not writing the page",
              file=sys.stderr)
        return 2
    today = pacific_today().isoformat()
    for j in scraped:
        j["seen"] = today
    all_mode = "--all" in argv
    jobs = allj if all_mode else [j for j in allj if wanted(j)]
    if INCOMPLETE:
        try:
            with open("docs/jobs.json", encoding="utf8") as f:
                previous = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            previous = []
        if not isinstance(previous, list):
            previous = []
        previous = [c for c in (carry_over(j) for j in previous) if c]
        if not all_mode:
            previous = [j for j in previous if wanted(j)]
        jobs = merge_incomplete(jobs, previous, INCOMPLETE)
        if not jobs:
            print(f"! Incomplete fetch from: {', '.join(INCOMPLETE)} with no postings to publish", file=sys.stderr)
            return 2
        failed_expanded = set(INCOMPLETE)
        if "State of Nevada" in failed_expanded:
            failed_expanded.update(name for _, name in STATE_DIVISIONS)
        carried_agencies = {j.get("agency") for j in previous if j.get("agency") in failed_expanded}
        with open("partial_failure.md", "w", encoding="utf8") as f:
            f.write(format_partial_failure(INCOMPLETE, carried_agencies, UNREADABLE))
    stamp = pacific_stamp()
    with open("jobs.json", "w", encoding="utf8") as f:
        json.dump(jobs, f, indent=2)
    with open("jobs.html", "w", encoding="utf8") as f:
        f.write(render(jobs, stamp))
    print(f"{len(scraped)} scraped postings ({len(allj)} total), {len(jobs)} kept")
    for j in jobs:
        print(f"  [{j['agency']}] {j['title']}  ({j['department']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
