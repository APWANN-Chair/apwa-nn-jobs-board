import datetime
import os
import unittest
from unittest import mock

import jobs

HERE = os.path.dirname(__file__)


def fixture(name):
    with open(os.path.join(HERE, "fixtures", name), encoding="utf8") as f:
        return f.read()


def job(title, department="", category="", agency="Test"):
    return {"title": title, "department": department, "category": category, "agency": agency}


class FilterTests(unittest.TestCase):
    KEEP = [
        job("Plans Examiner", "Community Development"),
        job("Building Inspector II", "Community Development"),
        job("PROFESSIONAL ENGINEER", "DEPARTMENT OF TRANSPORTATION"),
        job("ENGINEERING TECHNICIAN 4", "DEPARTMENT OF TRANSPORTATION"),
        job("PROJECT MANAGER 2 - MECHANICAL ENGINEER (UNCLASSIFIED)", "ADMIN - STATE PUBLIC WORKS DIVISION"),
        job("Public Works Director", "Public Works"),
        job("GIS Analyst", "Information Technology"),
        # Broader public works roles the chapter asked to include (Dec 2026)
        job("Water Treatment Plant Operator II", "Utilities"),
        job("Wastewater Treatment Operator III", "Public Works"),
        job("Water Plant Operator Apprentice (In-House Apprenticeship)", "Water Operations"),
        job("Utility Maintenance Supervisor", "Public Works"),
        job("Streets Maintenance Superintendent", "Public Works"),
        job("Fleet Manager", "Public Works"),
        job("Facilities Manager", "Community Services Department"),
        job("Solid Waste Program Coordinator", "Public Works"),
        job("Stormwater Program Specialist", "Community Services Department"),
        job("Survey Technician II", "Public Works"),
        job("CAD Technician", "Engineering"),
        # Mining regulation / reclamation (NDEP's BMRR), added Dec 2026
        job("RECLAMATION SPECIALIST", "DCNR - ENVIRONMENTAL PROTECTION", "Environmental"),
        job("MINING REGULATION BRANCH SUPERVISOR", "DCNR - ENVIRONMENTAL PROTECTION", "Environmental"),
        # Right-of-way roles are kept at the chapter's request (Dec 2026)
        job("RIGHT-OF-WAY AGENT 2", "DEPARTMENT OF TRANSPORTATION", "Transportation"),
        job("SENIOR RIGHT-OF-WAY AGENT", "DEPARTMENT OF TRANSPORTATION", "Transportation"),
        job("SUPERVISOR, RIGHT-OF-WAY", "DEPARTMENT OF TRANSPORTATION", "Transportation"),
        job("SUPERVISOR, RIGHT-OF-WAY SURVEY SERVICES", "DEPARTMENT OF TRANSPORTATION", "Transportation"),
        # Deputy / Assistant leadership, planners and GIS were wrongly dropped (review, Dec 2026)
        job("Deputy Public Works Director", "Public Works"),
        job("Deputy City Engineer", "Public Works"),
        job("Assistant Public Works Director", "Public Works"),
        job("Assistant Planner", "Community Development"),
        job("GIS Technician", "Information Technology"),
        job("Drafting Specialist (CAD)", "Information Technology"),
        # Planning and building parks (chapter's request, Dec 2026)
        job("Project Manager - Parks Planner", "Parks and Recreation", "Project Management", "City of Reno"),
        # Washoe County School District (Capital Projects / Facilities / Transportation leadership)
        job("Project Manager 1", "Capital Projects", "Administrative", "Washoe County School District"),
        job("Assistant Project Manager", "Capital Projects", "Administrative", "Washoe County School District"),
        job("Assistant Director of Transportation, Operations", "Washoe County School District",
            "Administrative", "Washoe County School District"),
        job("Director of Capital Projects", "Capital Projects", "Administrative", "Washoe County School District"),
    ]
    DROP = [
        job("Sewer Technician 1", "Public Works"),
        job("Sewer Technician 1, Sewer Technician 2 or Sewer Technician 3", "Public Works"),
        job("Police Officer", "Police"),
        job("Office Clerk", "Public Works"),
        job("Recreation Aide Lead- Sports", "Parks & Recreation"),
        job("Recreation Program Supervisor - Aquatics", "Parks & Recreation", "Parks and Beaches / Recreation / Management"),
        job("Public Health Preparedness Planner", "Health & Human Services", "Public Health"),
        job("Civil Engineer - Las Vegas", "DEPARTMENT OF TRANSPORTATION"),
        job("HIGHWAY CONSTRUCTION AID", "DEPARTMENT OF TRANSPORTATION"),
        job("Logistics Specialist", "Purchasing"),
        # Removed at the chapter's request (Dec 2026), with their real departments/categories
        job("AUTO BODY WORKER - SPARKS", "DEPARTMENT OF TRANSPORTATION", "Transportation / Automotive"),
        job("CHIEF PILOT - UNCLASSIFIED", "DEPARTMENT OF TRANSPORTATION", "Transportation / Airports"),
        job("COMMERCIAL VEHICLE SAFETY INSPECTOR", "DPS - HIGHWAY PATROL", "Code Enforcement / Public Safety / Automotive"),
        job("FACILITY SUPERVISOR 3", "DCNR - PARKS DIVISION", "Facility Management"),
        job("HIGHWAY MAINTENANCE SUPERVISOR 1 ( FERNLEY )", "DEPARTMENT OF TRANSPORTATION", "Construction Maintenance"),
        job("IT MANAGER 3", "DEPARTMENT OF TRANSPORTATION", "IT and Computers / Transportation"),
        job("REGULATORY ECONOMIST - UNCLASSIFIED", "PUBLIC UTILITIES COMMISSION", "Economic Development / Research"),
        job("SAFETY ASSOCIATE, ELEVATOR - UNDERFILL", "B&I - INDUSTRIAL RELATIONS DIVISION",
            "Code Enforcement / Public Safety / Investigative / Safety"),
        job("Water Utility Helper", "Distribution"),
        # Entry-level labor stays off the board
        job("Maintenance Worker II", "Public Works"),
        job("Equipment Operator I", "Public Works"),
        job("Utility Worker", "Public Works"),
        job("Deputy Sheriff", "Sheriff's Office"),
        job("Senior Engineer", "Engineering") | {"closes": "12/01/2020"},   # closing date already passed
        # Phase 1A filter fixes: NDOT non-PW roles, Sparks business license, Reno community engagement
        # Planner / superintendent titles outside public works (Dec 2026)
        job("CLINICAL PROGRAM PLANNER", "DHS - CHILD AND FAMILY SERVICES", "Professional / Program Management", "State of Nevada"),
        job("DEPUTY SUPERINTENDENT - UNCLASSIFIED", "NDE - DEPARTMENT OF EDUCATION", "Education", "State of Nevada"),
        job("HUMAN RESOURCES OFFICER 2", "DEPARTMENT OF TRANSPORTATION", "Human Resources / Transportation", "NDOT"),
        job("ADMIN SERVICES OFFICER 2", "DEPARTMENT OF TRANSPORTATION", "Administration / Transportation", "NDOT"),
        job("MANAGEMENT ANALYST 1", "DEPARTMENT OF TRANSPORTATION", "Transportation", "NDOT"),
        job("TRAINING OFFICER 1", "DEPARTMENT OF TRANSPORTATION", "Transportation", "NDOT"),
        job("PROGRAM OFFICER 2", "DEPARTMENT OF TRANSPORTATION", "Transportation", "NDOT"),
        job("Business License Compliance Officer", "Management Services", "Clerical & Data Entry / Code Enforcement", "City of Sparks"),
        job("Community Services Coordinator", "Community Engagement and Services",
            "Community Services / Project Management / Program Management", "City of Reno"),
        # WCSD non-PW roles: school head custodians (Site Facility Coordinator) and bus dispatch
        job("Site Facility Coordinator I (40 hrs./wk. 260 days)", "Huffaker Elementary School",
            "Education Support Professionals (ESP/Classified)", "Washoe County School District"),
        job("Dispatch Supervisor", "Transportation", "Administrative", "Washoe County School District"),
        job("HVAC Mechanical Technician (40 hrs/wk, 260 days)", "Maintenance",
            "Education Support Professionals (ESP/Classified)", "Washoe County School District"),
    ]

    def test_kept(self):
        for j in self.KEEP:
            with self.subTest(title=j["title"]):
                self.assertTrue(jobs.wanted(j))

    def test_dropped(self):
        for j in self.DROP:
            with self.subTest(title=j["title"]):
                self.assertFalse(jobs.wanted(j))

    def test_far_locations_dropped(self):
        for loc in ["Las Vegas", "Elko", "Ely", "Winnemucca", "Boulder City", "Indian Springs",
                    "Southern Nevada", "Beatty", "Orovada", "Carlin"]:
            with self.subTest(location=loc):
                self.assertFalse(jobs.wanted({**job("PROFESSIONAL ENGINEER", "DEPARTMENT OF TRANSPORTATION"),
                                              "location": loc}))

    def test_near_locations_kept(self):
        for loc in ["Carson City", "Reno", "Sparks", "Reno/Sparks", "Nevada", "Northern Nevada",
                    "Incline Village", "Fernley", "Fallon", ""]:
            with self.subTest(location=loc):
                self.assertTrue(jobs.wanted({**job("PROFESSIONAL ENGINEER", "DEPARTMENT OF TRANSPORTATION"),
                                             "location": loc}))

    def test_manual_always_kept(self):
        self.assertTrue(jobs.wanted({**job("Anything"), "manual": True}))

    def test_tmwa_roles_without_category(self):
        self.assertTrue(jobs.wanted(job("SCADA Specialist", "Engineering", "", "TMWA")))
        self.assertTrue(jobs.wanted(job("Cross Connection Specialist", "Water Quality", "", "TMWA")))
        self.assertTrue(jobs.wanted(job("Senior Engineer", "Engineering", "", "TMWA")))
        self.assertFalse(jobs.wanted(job("Water Utility Helper", "Distribution", "", "TMWA")))
        self.assertFalse(jobs.wanted(job("Accountant", "Finance", "", "TMWA")))


class ParserTests(unittest.TestCase):
    def test_neogov(self):
        out = jobs.parse(fixture("neogov.html"), "carsoncity", "Carson City")
        self.assertEqual([j["id"] for j in out], ["111", "222"])
        pe = out[0]
        self.assertEqual(pe["title"], "Plans Examiner")
        self.assertEqual(pe["url"], "https://www.governmentjobs.com/careers/carsoncity/jobs/111/plans-examiner")
        self.assertEqual(pe["department"], "Community Development")
        self.assertIn("$33.30", pe["salary"])
        self.assertEqual(pe["closes"], "Open until filled")
        self.assertEqual(pe["posted"], "Posted 3 days ago")
        self.assertEqual(pe["location"], "Carson City, NV")
        self.assertEqual(out[1]["location"], "")
        self.assertEqual(out[1]["title"], "Sewer Technician 1 & 2")

    def test_tmwa(self):
        with mock.patch.object(jobs, "fetch", return_value=fixture("tmwa.html")):
            out = jobs.collect_tmwa()
        self.assertEqual([j["title"] for j in out], ["Water Utility Helper", "Senior Engineer"])
        self.assertEqual(out[1]["url"], "https://jobs.tmwa.com/postings/43")
        self.assertEqual(out[1]["department"], "Engineering")

    def test_fernley_dedupes_and_skips_description_links(self):
        with mock.patch.object(jobs, "fetch", return_value=fixture("fernley.html")):
            out = jobs.collect_fernley()
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["title"], "Associate Planner")
        self.assertTrue(out[0]["url"].startswith("https://www.cityoffernley.org/Jobs.aspx?"))
        self.assertIn("&JobID=", out[0]["url"])

    def test_wcsd_skips_certified_and_coaching(self):
        import datetime
        with mock.patch.object(jobs, "fetch", return_value=fixture("wcsd.html")), \
             mock.patch.object(jobs, "pacific_today", return_value=datetime.date(2026, 12, 29)):
            out = jobs.collect_wcsd()
        self.assertEqual([j["id"] for j in out], ["2000018597", "2000018367", "2000018733"])
        pm = out[0]
        self.assertEqual(pm["agency"], "Washoe County School District")
        self.assertEqual(pm["title"], "Project Manager 1")
        self.assertEqual(pm["department"], "Capital Projects")
        self.assertEqual(pm["url"], "https://washoe.atenterprise.powerschool.com/ats/job_board_form?op=view&JOB_ID=2000018597&COMPANY_ID=00004845")
        self.assertEqual(pm["salary"], "")
        self.assertEqual(pm["closes"], "Open until filled")
        self.assertEqual(pm["posted"], "Posted 2 days ago")
        self.assertEqual(out[1]["closes"], "01/15/2027")
        self.assertEqual(out[1]["posted"], "Posted more than 30 days ago")

    def test_wcsd_pagination_and_dedupe(self):
        def wcsd_row(jid, title):
            return (f'<tr class="odd"><td><a href="/ats/job_board_form?op=view&JOB_ID={jid}&COMPANY_ID=00004845">View</a></td>'
                    f'<td></td><td>Administrative</td><td>N</td><td>{title}</td><td>27</td><td>Capital Projects</td>'
                    f'<td>12/28/2026</td><td></td></tr>')
        page0 = "".join(wcsd_row(i, f"PM {i}") for i in range(1, 101))
        page100 = wcsd_row(100, "PM 100") + wcsd_row(101, "PM 101")
        urls = []

        def fake_fetch(url, headers=None):
            urls.append(url)
            return page0 if "start_index=0&" in url else page100
        with mock.patch.object(jobs, "fetch", side_effect=fake_fetch), \
             mock.patch.object(jobs, "PAGE_DELAY", 0):
            out = jobs.collect_wcsd()
        self.assertEqual(len(out), 101)
        self.assertEqual(len(urls), 2)
        self.assertIn("start_index=100", urls[1])

    def test_fetch_failure_returns_empty(self):
        with mock.patch.object(jobs, "fetch", side_effect=OSError("down")), \
             mock.patch("sys.stderr"):
            self.assertEqual(jobs.collect_tmwa(), [])
            self.assertEqual(jobs.collect_fernley(), [])
            self.assertEqual(jobs.collect_wcsd(), [])


def neogov_page(*ids):
    return "".join(f'<li class="list-item" data-job-id="{i}"><a href="/careers/x/jobs/{i}/t">Engineer {i}</a>'
                   f'<ul class="list-meta"><li>Department: Public Works</li></ul></li>' for i in ids)


class PaginationTests(unittest.TestCase):
    def collect_with(self, pages, delay=0):
        urls = []

        def fake_fetch(url):
            urls.append(url)
            page = int(url.rsplit("page=", 1)[1].split("&")[0])
            return pages.get(page, "")
        with mock.patch.object(jobs, "AGENCIES", {"x": "X"}), \
             mock.patch.object(jobs, "PAGE_DELAY", delay), \
             mock.patch.object(jobs, "fetch", side_effect=fake_fetch), \
             mock.patch.object(jobs, "collect_tmwa", return_value=[]), \
             mock.patch.object(jobs, "collect_fernley", return_value=[]), \
             mock.patch.object(jobs, "collect_wcsd", return_value=[]), \
             mock.patch.object(jobs, "collect_manual", return_value=[]):
            return jobs.collect(), urls

    def test_overlapping_page_does_not_stop_early_and_dedupes(self):
        out, _ = self.collect_with({1: neogov_page(1, 2), 2: neogov_page(2), 3: neogov_page(3)})
        self.assertEqual([j["id"] for j in out], ["1", "2", "3"])

    def test_reads_past_ten_pages(self):
        out, _ = self.collect_with({p: neogov_page(p) for p in range(1, 36)})
        self.assertEqual(len(out), 35)

    def test_pauses_between_pages(self):
        with mock.patch("time.sleep") as sl:
            self.collect_with({1: neogov_page(1), 2: neogov_page(2)}, delay=1.0)
        self.assertGreaterEqual(sl.call_count, 2)
        self.assertTrue(all(c.args[0] >= 1.0 for c in sl.call_args_list))

    def test_requests_stable_sort(self):
        _, urls = self.collect_with({1: neogov_page(1)})
        self.assertIn("sort=PositionTitle", urls[0])


class IncompleteFetchTests(unittest.TestCase):
    def test_failed_page_marks_agency_incomplete(self):
        def fake_fetch(url):
            if "page=1&" in url:
                return neogov_page(1)
            raise OSError("timed out")
        with mock.patch.object(jobs, "AGENCIES", {"nv": "State of Nevada"}), \
             mock.patch.object(jobs, "PAGE_DELAY", 0), \
             mock.patch.object(jobs, "fetch", side_effect=fake_fetch), \
             mock.patch.object(jobs, "collect_tmwa", return_value=[]), \
             mock.patch.object(jobs, "collect_fernley", return_value=[]), \
             mock.patch.object(jobs, "collect_manual", return_value=[]), \
             mock.patch("sys.stderr"):
            jobs.collect()
        self.assertIn("State of Nevada", jobs.INCOMPLETE)

    def test_complete_run_has_no_incomplete(self):
        with mock.patch.object(jobs, "AGENCIES", {"x": "X"}), \
             mock.patch.object(jobs, "PAGE_DELAY", 0), \
             mock.patch.object(jobs, "fetch", side_effect=lambda u: neogov_page(1) if "page=1&" in u else ""), \
             mock.patch.object(jobs, "collect_tmwa", return_value=[]), \
             mock.patch.object(jobs, "collect_fernley", return_value=[]), \
             mock.patch.object(jobs, "collect_wcsd", return_value=[]), \
             mock.patch.object(jobs, "collect_manual", return_value=[]):
            jobs.collect()
        self.assertEqual(jobs.INCOMPLETE, [])

    def test_source_failures_are_recorded(self):
        with mock.patch.object(jobs, "fetch", side_effect=OSError("down")), mock.patch("sys.stderr"):
            jobs.INCOMPLETE.clear()
            jobs.collect_tmwa()
            jobs.collect_fernley()
            jobs.collect_wcsd()
        self.assertEqual(jobs.INCOMPLETE, ["TMWA", "City of Fernley", "Washoe County School District"])


class UnreadablePageTests(unittest.TestCase):
    """A redesigned site answers, but with nothing this script knows. That is a failure, not "no openings"."""
    NONE = '<div class="jobs-not-found-container"><h2>No jobs found.</h2></div>'

    def neogov(self, pages):
        with mock.patch.object(jobs, "AGENCIES", {"x": "X"}), mock.patch.object(jobs, "PAGE_DELAY", 0), \
             mock.patch.object(jobs, "fetch", side_effect=lambda u: pages[int(u.split("page=")[1].split("&")[0]) - 1]), \
             mock.patch.object(jobs, "collect_tmwa", return_value=[]), \
             mock.patch.object(jobs, "collect_fernley", return_value=[]), \
             mock.patch.object(jobs, "collect_wcsd", return_value=[]), \
             mock.patch.object(jobs, "collect_manual", return_value=[]), mock.patch("sys.stderr"):
            out = jobs.collect()
        return len(out), list(jobs.INCOMPLETE), list(jobs.UNREADABLE)

    def one(self, collector, page):
        jobs.INCOMPLETE.clear()
        jobs.UNREADABLE.clear()
        with mock.patch.object(jobs, "fetch", return_value=page), mock.patch("sys.stderr"):
            out = collector()
        return len(out), list(jobs.UNREADABLE)

    def test_neogov(self):
        self.assertEqual(self.neogov([self.NONE]), (0, [], []))
        self.assertEqual(self.neogov([neogov_page(1), self.NONE]), (1, [], []))
        self.assertEqual(self.neogov(["<main>New careers site</main>"]), (0, ["X"], ["X"]))
        self.assertEqual(self.neogov([""]), (0, ["X"], ["X"]))
        self.assertEqual(self.neogov([neogov_page(1), "<main>Please wait</main>"]), (1, ["X"], ["X"]))

    def test_tmwa_and_fernley(self):
        title = '<div id="contenttitle">Current Job Openings</div>'
        self.assertEqual(self.one(jobs.collect_tmwa, title), (0, []))
        self.assertEqual(self.one(jobs.collect_tmwa, title + '<a href="https://jobs.tmwa.com/x/detail/a1">Engineer</a>'), (0, ["TMWA"]))
        self.assertEqual(self.one(jobs.collect_tmwa, "<main>New</main>"), (0, ["TMWA"]))
        self.assertEqual(self.one(jobs.collect_fernley, '<div id="JobContent"></div>'), (0, []))
        self.assertEqual(self.one(jobs.collect_fernley, "<main>New</main>"), (0, ["City of Fernley"]))
        self.assertEqual(self.one(jobs.collect_wcsd, "<p>No jobs found</p>"), (0, []))
        self.assertEqual(self.one(jobs.collect_wcsd, "<title>Unsupported Browser</title>"), (0, ["Washoe County School District"]))

    def test_warning_names_the_site(self):
        msg = jobs.format_partial_failure(["TMWA", "City of Reno"], {"TMWA"}, ["TMWA"])
        self.assertRegex(msg, r"probably redesigned[^\n]*\n- TMWA\n\n")
        self.assertNotIn("redesigned", jobs.format_partial_failure(["TMWA"], {"TMWA"}))


class CarryOverTests(unittest.TestCase):
    def carried(self, closes, seen, today="2027-01-20", **extra):
        out = jobs.carry_over({"id": "1", "closes": closes, "seen": seen, **extra}, datetime.date.fromisoformat(today))
        return out and out["closes"]

    def test_dropped_after_two_weeks(self):
        self.assertEqual(self.carried("Continuous", "2027-01-06"), "Continuous")
        self.assertIsNone(self.carried("Continuous", "2027-01-05"))

    def test_closing_text_counts_from_the_day_it_was_seen(self):
        self.assertEqual(self.carried("Closes in 3 days", "2027-01-20"), "Closes in 3 days")
        self.assertEqual(self.carried("Closes in 3 days", "2027-01-18"), "Closes in 1 day")
        self.assertEqual(self.carried("Closes in 3 days", "2027-01-17"), "Closes today")
        self.assertIsNone(self.carried("Closes in 3 days", "2027-01-16"))
        self.assertIsNone(self.carried("Closes in 16 hours", "2027-01-19"))
        self.assertEqual(self.carried("Closes in 1 week", "2027-01-10"), "See posting")
        self.assertIsNone(self.carried("Closes in 1 week", "2027-01-06"))

    def test_day_after_day_and_postings_from_before_dates_were_kept(self):
        j = {"id": "1", "closes": "Closes in 3 days"}
        texts = []
        for d in range(1, 6):
            j = jobs.carry_over(j, datetime.date(2027, 1, d))
            texts.append(j and j["closes"])
            if not j:
                break
        self.assertEqual(texts, ["Closes in 3 days", "Closes in 2 days", "Closes in 1 day", "Closes today", None])


class FetchTests(unittest.TestCase):
    def test_retries_then_succeeds(self):
        resp = mock.MagicMock()
        resp.read.return_value = b"ok"
        with mock.patch("urllib.request.urlopen", side_effect=[OSError("500"), resp]) as op, \
             mock.patch("time.sleep"):
            self.assertEqual(jobs.fetch("https://example.gov"), "ok")
        self.assertEqual(op.call_count, 2)


class SecurityTests(unittest.TestCase):
    def row(self, **kw):
        base = {"id": "1", "agency": "A", "title": "T", "url": "https://example.gov/j",
                "salary": "", "category": "", "department": "", "closes": "", "posted": ""}
        return {**base, **kw}

    def test_only_http_links(self):
        for bad in ["javascript:alert(1)", " JavaScript:alert(1)", "data:text/html,x", "vbscript:x"]:
            with self.subTest(url=bad):
                page = jobs.render([self.row(url=bad)], "now")
                self.assertNotIn(bad.strip().split(":")[0].lower() + ":", page.lower())
        self.assertIn('href="https://example.gov/j"', jobs.render([self.row()], "now"))

    def test_text_is_escaped(self):
        page = jobs.render([self.row(title="<script>x()</script>", department='"><img src=x>',
                                     salary="<b>", closes="<i>", posted="<u>", agency="<a>")], "now")
        # Full payloads: the page's own markup legitimately contains fragments like '"><img class="logo"'.
        for raw in ["<script>x()</script>", '"><img src=x>', "<b>", "<i>", "<u>", "<a>"]:
            self.assertNotIn(raw, page)
        for escaped in ["&lt;script&gt;x()&lt;/script&gt;", "&quot;&gt;&lt;img src=x&gt;", "&lt;b&gt;"]:
            self.assertIn(escaped, page)

    def test_manual_entry_missing_field_is_clear_error(self):
        import json, tempfile
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "manual.json"), "w", encoding="utf8") as f:
                json.dump([{"agency": "RTC Washoe", "title": "Engineer"}], f)
            cwd = os.getcwd()
            os.chdir(tmp)
            try:
                with self.assertRaises(ValueError) as ctx:
                    jobs.collect_manual()
            finally:
                os.chdir(cwd)
        self.assertIn("url", str(ctx.exception))

    def manual(self, entries):
        import json, tempfile
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "manual.json"), "w", encoding="utf8") as f:
                json.dump(entries, f)
            cwd = os.getcwd()
            os.chdir(tmp)
            try:
                return jobs.collect_manual()
            finally:
                os.chdir(cwd)

    def test_manual_nulls_location_and_expires(self):
        import datetime
        base = {"agency": "RTC Washoe", "title": "Engineer", "url": "https://rtcwashoe.com/j"}
        with mock.patch.object(jobs, "pacific_today", return_value=datetime.date(2026, 12, 9)):
            out = self.manual([{**base, "closes": None, "salary": None, "location": "Reno"},
                               {**base, "url": "https://x.gov/old", "expires": "2026-12-08"},
                               {**base, "url": "https://x.gov/today", "expires": "2026-12-09"},
                               {**base, "url": "https://x.gov/explicit", "closes": "Open until filled", "expires": "2026-12-20"}])
            self.assertEqual([j["url"] for j in out],
                             ["https://rtcwashoe.com/j", "https://x.gov/today", "https://x.gov/explicit"])
            self.assertEqual((out[0]["closes"], out[0]["salary"], out[0]["location"]), ("See posting", "", "Reno"))
            self.assertEqual(out[1]["closes"], "12/09/2026")
            self.assertEqual(out[2]["closes"], "Open until filled")
            self.assertIn("Engineer", jobs.render(out, "now"))
            with self.assertRaises(ValueError) as ctx:
                self.manual([{**base, "expires": "12/31/2026"}])
        self.assertIn("YYYY-MM-DD", str(ctx.exception))


class TimeTests(unittest.TestCase):
    def utc(self, *a):
        import datetime
        return datetime.datetime(*a, tzinfo=datetime.timezone.utc)

    def test_pacific_standard_and_daylight(self):
        self.assertEqual(jobs.pacific_stamp(self.utc(2026, 12, 8, 17, 0)), "Dec 08, 2026 09:00 AM PT")
        self.assertEqual(jobs.pacific_stamp(self.utc(2026, 7, 6, 17, 0)), "Jul 06, 2026 10:00 AM PT")

    def test_dst_boundaries_2026(self):
        # DST starts Sun Mar 8 2026 at 2am PST (10:00 UTC); ends Sun Nov 1 2026 at 2am PDT (09:00 UTC)
        self.assertEqual(jobs.pacific_stamp(self.utc(2026, 3, 8, 9, 59)), "Mar 08, 2026 01:59 AM PT")
        self.assertEqual(jobs.pacific_stamp(self.utc(2026, 3, 8, 10, 0)), "Mar 08, 2026 03:00 AM PT")
        self.assertEqual(jobs.pacific_stamp(self.utc(2026, 11, 1, 8, 59)), "Nov 01, 2026 01:59 AM PT")
        self.assertEqual(jobs.pacific_stamp(self.utc(2026, 11, 1, 9, 0)), "Nov 01, 2026 01:00 AM PT")

    def test_pacific_today(self):
        import datetime
        # 6pm PST on Dec 8 is already Dec 9 in UTC
        self.assertEqual(jobs.pacific_today(self.utc(2026, 12, 9, 2, 0)), datetime.date(2026, 12, 8))
        self.assertEqual(jobs.pacific_today(self.utc(2026, 12, 9, 17, 0)), datetime.date(2026, 12, 9))


class TidyTests(unittest.TestCase):
    def test_all_caps_become_title_case(self):
        cases = {
            "ENGINEERING TECHNICIAN 4": "Engineering Technician 4",
            "PROJECT MANAGER 2 - MECHANICAL ENGINEER (UNCLASSIFIED)": "Project Manager 2 - Mechanical Engineer (Unclassified)",
            "PROFESSIONAL ENGINEERING SPECIALIST, P.E.": "Professional Engineering Specialist, P.E.",
            "STAFF 2 ASSOCIATE ENGINEER- CARSON CITY": "Staff 2 Associate Engineer- Carson City",
            "DEPARTMENT OF TRANSPORTATION": "Department of Transportation",
            "DCNR - DIVISION OF WATER RESOURCES": "DCNR - Division of Water Resources",
            "ADMIN - STATE PUBLIC WORKS DIVISION": "Admin - State Public Works Division",
            "GIS ANALYST II": "GIS Analyst II",
            "SUPERVISOR, RIGHT-OF-WAY": "Supervisor, Right-of-Way",
            "TMWRF WASTEWATER PLANT OPERATOR": "TMWRF Wastewater Plant Operator",
            "TMWA SCADA EIT PLS RTC TRFMA SWPPP": "TMWA SCADA EIT PLS RTC TRFMA SWPPP",
        }
        for raw, want in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(jobs.tidy(raw), want)

    def test_mixed_case_untouched(self):
        for t in ["Plans Examiner", "BUILDING INSPECTOR (Intermittent)", "Sewer Technician 1", ""]:
            self.assertEqual(jobs.tidy(t), t)

    def test_render_uses_tidy(self):
        page = jobs.render([{"id": "1", "agency": "State of Nevada", "title": "PROFESSIONAL ENGINEER",
                             "url": "https://x.gov", "salary": "", "category": "",
                             "department": "DEPARTMENT OF TRANSPORTATION", "closes": "", "posted": ""}], "now")
        self.assertIn("Professional Engineer", page)
        self.assertIn("Department of Transportation", page)


class LogoTests(unittest.TestCase):
    DOCS = os.path.join(os.path.dirname(HERE), "docs")

    def test_logo_files_exist_and_are_small_pngs(self):
        self.assertGreaterEqual(len(jobs.LOGOS), 12)
        for name in list(jobs.AGENCIES.values()) + ["TMWA", "City of Fernley", "Washoe County School District"]:
            self.assertIn(name, jobs.LOGOS)
        for agency, rel in jobs.LOGOS.items():
            with self.subTest(agency=agency):
                path = os.path.join(self.DOCS, rel)
                self.assertTrue(os.path.isfile(path), path)
                with open(path, "rb") as f:
                    self.assertEqual(f.read(8), b"\x89PNG\r\n\x1a\n")
                self.assertLess(os.path.getsize(path), 40 * 1024)


class AgencyCellTests(unittest.TestCase):
    def page(self, agency):
        return jobs.render([{"id": "1", "agency": agency, "title": "Engineer", "url": "https://x.gov",
                             "salary": "", "category": "", "department": "", "closes": "", "posted": ""}], "now")

    def test_logo_for_known_agency(self):
        self.assertIn('<img class="logo" src="logos/reno.png" alt=""', self.page("City of Reno"))

    def test_initials_badge_otherwise(self):
        for agency, want in {"TMWA": "TMWA", "Carson City": "CC", "City of Fernley": "CF", "RTC Washoe": "RTC"}.items():
            self.assertEqual(jobs.initials(agency), want)
        # Every board agency now has a logo, so check the badge with agencies that don't.
        for agency, want in {"Example Water District": "EWD", "Incline Village GID": "GID"}.items():
            with self.subTest(agency=agency):
                self.assertIn(f'<span class="badge" aria-hidden="true">{want}</span>', self.page(agency))


class DetailFormatTests(unittest.TestCase):
    def test_salary(self):
        cases = {
            "Full-Time – $60,447.60 – $89,324.64 Annually": ("$60,448 – $89,325 / yr", "Full-Time"),
            "FULL-TIME – $33.30 – $46.62 Hourly": ("$33.30 – $46.62 / hr", "Full-Time"),
            "Unclassified Full-Time – $138,385.00 Annually": ("$138,385 / yr", "Unclassified Full-Time"),
            "Intermittent – $39.28 – $51.08 Hourly": ("$39.28 – $51.08 / hr", "Intermittent"),
            "$26.71 Full-Time": ("$26.71", "Full-Time"),
            "": ("", ""),
            "Depends on experience": ("Depends on experience", ""),
            "$110,000 Annual": ("$110,000 / yr", ""),
            "Pay: $, see posting": ("Pay: $, see posting", ""),
        }
        for raw, want in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(jobs.format_salary(raw), want)

    def test_format_open_date(self):
        import datetime
        today = datetime.date(2026, 12, 29)
        cases = {
            "12/29/2026": "Posted today",
            "12/28/2026": "Posted yesterday",
            "12/24/2026": "Posted 5 days ago",
            "11/29/2026": "Posted 30 days ago",
            "11/17/2026": "Posted more than 30 days ago",
            "12/31/2026": "",
            "": "",
        }
        for raw, want in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(jobs.format_open_date(raw, today), want)

    def test_posted(self):
        cases = {"Posted more than 30 days ago": ("30+ days ago", False), "Posted 5 days ago": ("5 days ago", True),
                 "Posted 1 day ago": ("1 day ago", True), "Posted 1 week ago": ("1 week ago", True),
                 "Posted 2 weeks ago": ("2 weeks ago", False), "Posted today": ("today", True),
                 "Added by APWA": ("Added by APWA", False), "": ("", False)}
        for raw, want in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(jobs.format_posted(raw), want)

    def test_closing_soon(self):
        import datetime
        today = datetime.date(2026, 12, 9)
        for c in ["Closes in 1 day", "Closes in 2 days", "Closes in 1 week", "Closes today", "12/12/2026", "12/16/2026"]:
            self.assertTrue(jobs.closing_soon(c, today), c)
        for c in ["Closes in 3 weeks", "Continuous", "Open until filled", "01/31/2027", "12/17/2026", ""]:
            self.assertFalse(jobs.closing_soon(c, today), c)

    def test_render_shows_new_and_soon(self):
        page = jobs.render([{"id": "1", "agency": "A", "title": "Engineer", "url": "https://x.gov",
                             "salary": "Full-Time – $60,447.60 – $89,324.64 Annually", "category": "",
                             "department": "", "closes": "Closes in 2 days", "posted": "Posted 3 days ago"}], "now")
        self.assertIn('<span class="new">New</span>', page)
        self.assertIn('class="soon"', page)
        self.assertIn("$60,448 – $89,325 / yr", page)


class HeaderTests(unittest.TestCase):
    def test_hero_and_agency_strip(self):
        page = jobs.render([], "now")
        self.assertIn('<header class="hero">', page)
        strip = page.split('<ul class="from"', 1)[1].split("</ul>", 1)[0]
        for name in jobs.BOARD_AGENCIES:
            self.assertIn(f"<span>{name}</span>", strip)
        for name in ["NDOT", "NDEP", "RTC Washoe", "TRFMA", "TRI-GID", "City of Fallon"]:
            self.assertIn(name, jobs.BOARD_AGENCIES)
            self.assertIn(f"<option>{name}</option>", page)
        self.assertIn('src="logos/nevada.png"', strip)


class DepartmentLogoTests(unittest.TestCase):
    def page(self, department):
        return jobs.render([{"id": "1", "agency": "Carson City", "title": "Engineer", "url": "https://x.gov", "salary": "",
                             "category": "", "department": department, "closes": "", "posted": ""}], "now")

    def test_carson_public_works_gets_its_own_logo(self):
        row = self.page("Public Works").split('<tbody id="t" role="rowgroup">', 1)[1]
        self.assertIn('src="logos/carson-pw.png"', row)

    def test_other_carson_departments_use_city_seal(self):
        row = self.page("Community Development").split('<tbody id="t" role="rowgroup">', 1)[1]
        self.assertIn('src="logos/carson.png"', row)
        self.assertNotIn("carson-pw", row)

    def test_department_logo_file_exists(self):
        for rel in jobs.DEPT_LOGOS.values():
            self.assertTrue(os.path.isfile(os.path.join(os.path.dirname(HERE), "docs", rel)))


class DivisionTests(unittest.TestCase):
    def test_state_jobs_labelled_by_division(self):
        cases = {"DEPARTMENT OF TRANSPORTATION": "NDOT", "DCNR - ENVIRONMENTAL PROTECTION": "NDEP",
                 "DCNR - DIVISION OF WATER RESOURCES": "Division of Water Resources",
                 "ADMIN - STATE PUBLIC WORKS DIVISION": "State Public Works Division",
                 "DCNR - PARKS DIVISION": "State of Nevada", "": "State of Nevada"}
        for dept, want in cases.items():
            with self.subTest(dept=dept):
                self.assertEqual(jobs.state_division(dept), want)

    def test_collect_relabels_state_jobs_only(self):
        page = ('<li class="list-item" data-job-id="9"><a href="/careers/nv/jobs/9/x">PROFESSIONAL ENGINEER</a>'
                '<ul class="list-meta"><li>Carson City</li><li>Department: DEPARTMENT OF TRANSPORTATION</li></ul></li>')
        with mock.patch.object(jobs, "AGENCIES", {"nv": "State of Nevada", "carsoncity": "Carson City"}), \
             mock.patch.object(jobs, "PAGE_DELAY", 0), \
             mock.patch.object(jobs, "fetch", side_effect=lambda u: page if "page=1" in u else ""), \
             mock.patch.object(jobs, "collect_tmwa", return_value=[]), \
             mock.patch.object(jobs, "collect_fernley", return_value=[]), \
             mock.patch.object(jobs, "collect_wcsd", return_value=[]), \
             mock.patch.object(jobs, "collect_manual", return_value=[]):
            out = jobs.collect()
        self.assertEqual([j["agency"] for j in out], ["NDOT", "Carson City"])

    def test_division_logos(self):
        self.assertEqual(jobs.LOGOS["NDOT"], "logos/ndot.png")
        self.assertEqual(jobs.LOGOS["NDEP"], "logos/ndep.png")
        self.assertEqual(jobs.LOGOS["State Public Works Division"], "logos/nvpw.png")
        self.assertEqual(jobs.LOGOS["Division of Water Resources"], "logos/ndep.png")


class SortTests(unittest.TestCase):
    def test_posted_days(self):
        cases = {"Posted today": 0, "Posted yesterday": 1, "Posted 5 days ago": 5, "Posted 1 week ago": 7,
                 "Posted 3 weeks ago": 21, "Posted more than 30 days ago": 31, "Added by APWA": 0, "": 999}
        for raw, want in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(jobs.posted_days(raw), want)

    def test_close_days(self):
        import datetime
        today = datetime.date(2026, 12, 9)
        cases = {"Closes today": 0, "Closes tomorrow": 1, "Closes in 2 days": 2, "Closes in 1 week": 7,
                 "Closes in 3 weeks": 21, "01/31/2027": 53, "12/31/26": 22, "12/01/2026": -8,
                 "2027-01-31": 53, "2026-12-01": -8, "2026-02-30": 9999,
                 "Continuous": 9999, "Open until filled": 9999, "See posting": 9999, "": 9999}
        for raw, want in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(jobs.close_days(raw, today), want)

    def test_render_has_sort_control_and_keys(self):
        page = jobs.render([{"id": "1", "agency": "A", "title": "Engineer", "url": "https://x.gov", "salary": "",
                             "category": "", "department": "", "closes": "Closes in 2 days",
                             "posted": "Posted 5 days ago"}], "now")
        self.assertIn('<select id="s" aria-label="Sort">', page)
        self.assertIn('data-new="5"', page)
        self.assertIn('data-close="2"', page)


class PageExtrasTests(unittest.TestCase):
    def test_hours_and_months(self):
        self.assertEqual([jobs.close_days(t) for t in ("Closes in 16 hours", "Closes in 30 hours", "Closes in 5 minutes", "Closes in 5 months")], [0, 1, 0, 150])

    def test_submit_link_and_labels(self):
        j = {**job('Engineer "A" & <B>', agency="City of Reno"), "id": "1", "url": "https://x.gov/1", "salary": "", "closes": "Closes in 16 hours", "posted": ""}
        page = jobs.render([j], "now")
        self.assertRegex(page, r'<a href="mailto:APWANN\.Chair@gmail\.com\?subject=Job%20posting[^"]*Closing%20date%3A[^"]*">Submit a job</a>')
        self.assertIn('aria-label="View &amp; Apply: Engineer &quot;A&quot; &amp; &lt;B&gt;, City of Reno"', page)
        self.assertIn('<span class="soon">Closes in 16 hours</span>', page)
        self.assertEqual((page.count('<td role="cell"'), page.count("<td")), (5, 5))


class RenderTests(unittest.TestCase):
    def test_renders_rows_and_count(self):
        rows = [{"id": "1", "agency": "Carson City", "title": "Plans Examiner",
                 "url": "https://www.governmentjobs.com/x", "salary": "", "category": "",
                 "department": "", "closes": "", "posted": ""}]
        page = jobs.render(rows, "Dec 08, 2026")
        self.assertIn("Plans Examiner", page)
        self.assertIn("Dec 08, 2026", page)
        self.assertIn("updated daily", page)
        self.assertNotIn("updated every Monday", page)


class GroupJobsTests(unittest.TestCase):
    def make(self, **kw):
        base = {"id": "1", "agency": "NDOT", "title": "ENGINEERING TECHNICIAN 3",
                "url": "https://example.gov/1", "salary": "Full-Time – $53,244.00 – $78,153.84 Annually",
                "category": "Engineering", "department": "DEPARTMENT OF TRANSPORTATION",
                "location": "Carson City", "closes": "Continuous", "posted": "Posted more than 30 days ago"}
        return {**base, **kw}

    def test_group_jobs_key(self):
        items = [
            self.make(id="1", url="https://example.gov/1", location="Carson City"),
            self.make(id="2", title="Engineering Technician 3", url="https://example.gov/2", location="carson city "),
            self.make(id="3", title="Engineering Technician 3", url="https://example.gov/3", location="Sparks"),
            self.make(id="4", agency="NDEP", url="https://example.gov/4", location="Carson City"),
            self.make(id="5", salary="Full-Time – $60,000.00 Annually", url="https://example.gov/5"),
            self.make(id="6", salary="Underfill Full-Time – $53,244.00 – $78,153.84 Annually",
                      url="https://example.gov/6"),
        ]
        groups = jobs.group_jobs(items)
        self.assertEqual([len(g) for g in groups], [2, 1, 1, 1, 1])

    def test_render_collapses_duplicates_and_escapes(self):
        items = [
            self.make(id="1", url="https://example.gov/1", location="Carson City",
                      closes="Continuous", posted="Posted more than 30 days ago"),
            self.make(id="2", url="https://example.gov/2", location="Carson City",
                      closes="Closes in 2 days", posted="Posted 1 day ago"),
            self.make(id="3", url="javascript:alert(1)", location="Carson City",
                      closes="Continuous", posted="Posted 2 weeks ago"),
            self.make(id="4", url="https://example.gov/4", location="Sparks<script>",
                      closes="Continuous", posted="Posted 2 weeks ago"),
        ]
        page = jobs.render(items, "now")
        tbody = page.split('<tbody id="t" role="rowgroup">', 1)[1].split("</tbody>", 1)[0]
        self.assertEqual(tbody.count("<tr "), 2)
        self.assertIn('<span class="multi">3 openings</span>', tbody)
        self.assertIn('data-new="1"', tbody)
        self.assertIn('data-close="2"', tbody)
        self.assertIn('data-count="3"', tbody)
        self.assertIn("4 openings", page)
        self.assertIn("Sparks&lt;script&gt;", tbody)
        self.assertIn(">Opening 1</a>", tbody)
        self.assertIn(">Opening 2</a>", tbody)
        self.assertIn('href="https://example.gov/1"', tbody)
        self.assertIn('href="https://example.gov/2"', tbody)
        self.assertIn('href="https://example.gov/4"', tbody)
        self.assertNotIn("javascript:", tbody.lower())
        self.assertNotIn("<script>", tbody)

    def test_primary_prefers_valid_url_and_stays_consistent(self):
        items = [
            self.make(id="1", url="javascript:alert(1)", location="Carson City",
                      closes="Closes in 1 day", posted="Posted today"),
            self.make(id="2", url="https://example.gov/valid", location="Carson City",
                      closes="Closes in 5 days", posted="Posted 2 weeks ago"),
        ]
        page = jobs.render(items, "now")
        tbody = page.split('<tbody id="t" role="rowgroup">', 1)[1].split("</tbody>", 1)[0]
        self.assertIn('<a class="title" href="https://example.gov/valid"', tbody)
        self.assertIn('<a class="apply" href="https://example.gov/valid"', tbody)
        self.assertIn('data-close="5"', tbody)
        self.assertIn('Closes in 5 days', tbody)
        self.assertIn('2 weeks ago', tbody)
        self.assertNotIn('Closes in 1 day', tbody)


class MergeIncompleteTests(unittest.TestCase):
    def test_no_incomplete_returns_fresh(self):
        fresh = [{"id": "1", "agency": "City of Reno", "title": "Engineer"}]
        prev = [{"id": "2", "agency": "TMWA", "title": "Old"}]
        self.assertEqual(jobs.merge_incomplete(fresh, prev, []), fresh)

    def test_partial_carryover_for_single_agency(self):
        fresh = [{"id": "1", "agency": "City of Reno", "title": "Fresh Reno"}]
        prev = [{"id": "2", "agency": "City of Reno", "title": "Old Reno"},
                {"id": "3", "agency": "TMWA", "title": "Cached TMWA"}]
        merged = jobs.merge_incomplete(fresh, prev, ["TMWA"])
        self.assertEqual([j["title"] for j in merged], ["Fresh Reno", "Cached TMWA"])

    def test_state_of_nevada_incomplete_carries_over_only_divisions_with_cache(self):
        fresh = [
            {"id": "1", "agency": "City of Reno", "title": "Fresh Reno"},
            {"id": "2", "agency": "NDOT", "title": "Partial NDOT"},
            {"id": "3", "agency": "State Public Works Division", "title": "Fresh SPWD"},
        ]
        prev = [
            {"id": "10", "agency": "NDOT", "title": "Cached NDOT"},
            {"id": "10", "agency": "NDOT", "title": "Duplicate Cached NDOT"},
            {"id": "11", "agency": "NDEP", "title": "Cached NDEP"},
            {"id": "12", "agency": "Division of Water Resources", "title": "Cached DWR"},
            {"id": "14", "agency": "State of Nevada", "title": "Cached State"},
            {"id": "15", "agency": "City of Reno", "title": "Old Reno"},
        ]
        merged = jobs.merge_incomplete(fresh, prev, ["State of Nevada"])
        self.assertEqual(
            [j["title"] for j in merged],
            ["Fresh Reno", "Fresh SPWD", "Cached NDOT", "Cached NDEP", "Cached DWR", "Cached State"],
        )

    def test_empty_cache_preserves_partial_fresh(self):
        fresh = [{"id": "2", "agency": "NDOT", "title": "Partial NDOT"}]
        self.assertEqual(jobs.merge_incomplete(fresh, [], ["State of Nevada"]), fresh)

    def test_format_partial_failure_distinguishes_cached_and_uncached(self):
        msg = jobs.format_partial_failure(["State of Nevada", "TMWA"], {"NDOT", "NDEP"})
        self.assertIn("State of Nevada (NDOT, NDEP)", msg)
        self.assertIn("Carried over cached postings for:", msg)
        self.assertIn("Failed to load (no cached postings available to carry over):\n- TMWA", msg)

        no_cache_msg = jobs.format_partial_failure(["TMWA"], set())
        self.assertNotIn("Carried over", no_cache_msg)
        self.assertIn("- TMWA", no_cache_msg)


class MainPipelineTests(unittest.TestCase):
    def run_main(self, collected, incomplete=None, cached_raw=None, argv=()):
        import io, tempfile
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "docs"), exist_ok=True)
            if cached_raw is not None:
                with open(os.path.join(tmp, "docs", "jobs.json"), "w", encoding="utf8") as f:
                    f.write(cached_raw)
            cwd = os.getcwd()
            os.chdir(tmp)
            try:
                def fake_collect():
                    jobs.INCOMPLETE[:] = list(incomplete or [])
                    return list(collected)
                out, err = io.StringIO(), io.StringIO()
                with mock.patch.object(jobs, "monitor_trigid"), \
                     mock.patch.object(jobs, "collect", side_effect=fake_collect), \
                     mock.patch("sys.stdout", out), \
                     mock.patch("sys.stderr", err):
                    code = jobs.main(list(argv))
                files = {}
                for name in ("jobs.json", "jobs.html", "partial_failure.md"):
                    if os.path.exists(name):
                        with open(name, encoding="utf8") as f:
                            files[name] = f.read()
                return code, out.getvalue(), err.getvalue(), files
            finally:
                os.chdir(cwd)

    def test_manual_only_does_not_bypass_zero_scraped_guard(self):
        manual_only = [{**job("Engineer", "Engineering", agency="RTC Washoe"),
                        "id": "m1", "url": "https://rtcwashoe.com/j", "manual": True}]
        code, _, err, files = self.run_main(manual_only, incomplete=[])
        self.assertEqual(code, 2)
        self.assertIn("No postings fetched", err)
        self.assertNotIn("jobs.html", files)

    def test_malformed_cache_is_handled_and_partial_report_accurate(self):
        fresh = [{**job("Senior Civil Engineer", "Utility Services", "Engineering", "City of Reno"),
                  "id": "1", "url": "https://example.gov/1", "salary": "", "closes": "Continuous", "posted": ""}]
        code, out, _, files = self.run_main(fresh, incomplete=["TMWA"], cached_raw="{not json")
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("1 scraped postings"))
        self.assertIn("no cached postings available to carry over", files["partial_failure.md"])
        self.assertNotIn("Carried over cached postings", files["partial_failure.md"])

    def test_cached_previous_filtered_by_wanted_unless_all(self):
        import json
        fresh = [{**job("Senior Civil Engineer", "Utility Services", "Engineering", "City of Reno"),
                  "id": "1", "url": "https://example.gov/1", "salary": "", "closes": "Continuous", "posted": ""}]
        cached = [
            {**job("TRAINING OFFICER 1", "DEPARTMENT OF TRANSPORTATION", "Transportation", "NDOT"),
             "id": "c1", "url": "https://example.gov/c1", "salary": "", "closes": "Continuous", "posted": ""},
            {**job("Senior Engineer", "Engineering", "Engineering", "NDOT"),
             "id": "c2", "url": "https://example.gov/c2", "salary": "", "closes": "12/01/2020", "posted": ""},
            {**job("Civil Engineer", "DEPARTMENT OF TRANSPORTATION", "Engineering", "NDOT"),
             "id": "c3", "url": "https://example.gov/c3", "salary": "", "closes": "Continuous", "posted": ""},
        ]
        code, _, _, files = self.run_main(fresh, incomplete=["State of Nevada"], cached_raw=json.dumps(cached))
        self.assertEqual(code, 0)
        saved = json.loads(files["jobs.json"])
        self.assertEqual([j["id"] for j in saved], ["1", "c3"])
        self.assertEqual([j["seen"] for j in saved], [jobs.pacific_today().isoformat()] * 2)
        self.assertIn("State of Nevada (NDOT)", files["partial_failure.md"])

        code_all, _, _, files_all = self.run_main(
            fresh, incomplete=["State of Nevada"], cached_raw=json.dumps(cached), argv=["--all"]
        )
        self.assertEqual(code_all, 0)
        saved_all = json.loads(files_all["jobs.json"])
        self.assertEqual([j["id"] for j in saved_all], ["1", "c1", "c2", "c3"])


if __name__ == "__main__":
    unittest.main()
