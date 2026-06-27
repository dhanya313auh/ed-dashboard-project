# Power BI Upgrade Guide — Emergency Department Dashboard

This guide upgrades `EMERGENCY_DEPARTMENT_DASHBOARD.pbix` (the original file, kept in
`powerbi/original/` for reference) from a *descriptive* dashboard — what happened — into
an *operational* one — what needs attention right now. Everything below references the
table and field names already in your model, so you can paste it straight into Power BI
Desktop.

Your model today: table **`Hospital ER_Data (1)`** with `Patient Waittime`,
`Admission Status`, `Age Group`, `Department Referral`, `Patient Gender`, `Patient Race`,
`Patient Admitted date`, `SATISFACTION SCORE`, `Wait Time Status`, `Wait time Interval`,
plus a **`Date Table`** (`Date`, `Day Name`, `Month`, `Year`).

---

## 1. New DAX measures

Add these in a dedicated **Measures** table (Modeling → New Table → blank, then add
measures to it) so they're not scattered across the data table — easier to find and
keeps the data table read-only.

```dax
-- Core volume (you likely already have this as [No of Patients])
Total Visits = COUNTROWS('Hospital ER_Data (1)')

-- Left-Without-Being-Seen rate — the single most-watched ED safety metric
LWBS Rate % =
DIVIDE(
    CALCULATE([Total Visits], 'Hospital ER_Data (1)'[Admission Status] = "Left Without Being Seen"),
    [Total Visits]
)

-- % of patients seen within a 30-minute target — adjust the threshold to your SLA
SLA Compliance % (30 min) =
DIVIDE(
    CALCULATE([Total Visits], 'Hospital ER_Data (1)'[Patient Waittime] <= 30),
    [Total Visits]
)

Admission Rate % =
DIVIDE(
    CALCULATE([Total Visits], 'Hospital ER_Data (1)'[Admission Status] = "Admitted"),
    [Total Visits]
)

Median Wait Time =
MEDIAN('Hospital ER_Data (1)'[Patient Waittime])
-- Pair with AVG WAIT TIME on the same card. Median resists being skewed by a few
-- very long waits, so when median and average diverge a lot, that's itself a signal.

Avg Satisfaction Score =
AVERAGE('Hospital ER_Data (1)'[SATISFACTION SCORE])

-- 7-day rolling average wait — smooths daily noise so trend lines are readable
Wait Time (7-day avg) =
AVERAGEX(
    DATESINPERIOD('Date Table'[Date], MAX('Date Table'[Date]), -7, DAY),
    CALCULATE([Median Wait Time])
)

-- Month-over-month visit growth, for the Monthly View page
Visits MoM % =
VAR CurrentVisits = [Total Visits]
VAR PriorVisits = CALCULATE([Total Visits], DATEADD('Date Table'[Date], -1, MONTH))
RETURN DIVIDE(CurrentVisits - PriorVisits, PriorVisits)

-- Dynamic callout text for a card visual — turns a number into a sentence
Status Narrative =
VAR W = [Median Wait Time]
RETURN
    SWITCH(
        TRUE(),
        W <= 20, "Normal — flow is on target.",
        W <= 35, "Busy — watch admissions closely.",
        "Critical — escalate staffing now."
    )
```

If `Patient Waittime` doesn't already exist as a plain numeric column (some exports only
store `Wait Time Status` / `Wait time Interval` as text buckets), add it as a calculated
column first: `Patient Waittime = DATEDIFF([Triage Time], [Seen Time], MINUTE)` adapted to
whatever timestamp fields you have, or import it numerically from source.

## 2. Two new pages worth adding

**Page: "Flow & Throughput"**
- Card row: `LWBS Rate %`, `SLA Compliance % (30 min)`, `Median Wait Time`, `Admission Rate %`
- Line chart: `Wait Time (7-day avg)` by `Date Table[Date]`
- **Matrix visual** with `Day Name` on rows and an `Hour` column (add a calculated column
  `Hour = HOUR('Hospital ER_Data (1)'[Patient Admitted date])` if you don't have one) on
  columns, values = `Total Visits`. Apply **conditional formatting → background color
  scale** to turn this into a staffing heatmap natively — no custom visual needed.
- Bar chart: `Department Referral` by `Median Wait Time`, sorted descending, with data
  labels — instantly shows which department is the bottleneck.

**Page: "Quality & Equity"**
- `Avg Satisfaction Score` trend by month
- Scatter chart: `Patient Waittime` (X) vs `SATISFACTION SCORE` (Y), to make the
  wait-satisfaction relationship explicit rather than implied
- Clustered bar: `Median Wait Time` and `SLA Compliance %` broken out by `Patient Race`
  and `Patient Gender` — keep this page even if the numbers look fine; routinely checking
  for unequal wait times across demographic groups is a standard part of hospital quality
  programs, not just a nice-to-have.

## 3. Improvements to your existing 3 pages

- **Conditional formatting on the pivot tables** (Monthly View / Consolidated View): select
  the `Patient Waittime` or `No of Patients` value field → Conditional formatting →
  Background color, so the existing tables double as heatmaps without adding visuals.
- **Drillthrough**: set `Patient Details` as a drillthrough target filtered by
  `Department Referral` and `Admission Status`, so right-clicking a bar on Consolidated
  View jumps straight to the patient list behind it.
- **Tooltips page**: build a small hidden page (Median Wait Time, LWBS Rate %, top
  referral department) and set it as the report-level tooltip — hovering any chart now
  surfaces context instead of just the one value under the cursor.
- **Bookmarks** for "This Week" / "This Month" / "This Year" date presets, added as a
  button group at the top of each page — most viewers won't touch the slicer otherwise.

## 4. Data model housekeeping

- Mark `Date Table` as the official date table (right-click → **Mark as Date Table**) if
  not already done — required for `DATEADD`/`DATESINPERIOD` to work correctly.
- **De-identify before this goes anywhere shared.** If the table has a patient name
  field, drop it from the report-facing model (or hash `Patient Id` with a Power Query
  step) — a hospital BI tool with names visible to anyone who can open the file is a
  privacy liability, not just a polish issue.
- If `Department Referral` repeats across thousands of rows, consider splitting it into
  its own small dimension table and relating it back — keeps the model smaller and lets
  you add department-level attributes (e.g., bed count) later without touching the fact
  table.

## 5. Publishing

Once you're happy with it: **File → Publish → Power BI Service**, then in the Service set
a **data alert** on `LWBS Rate %` and `SLA Compliance %` so a Teams/email notification
fires automatically when either crosses target — turns the dashboard from something
people check into something that checks on them.
