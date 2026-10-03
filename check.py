"""Step 5: the project's check. Recount with different code, in plain Python straight from the downloaded files (the csv and zipfile modules, the calendar from datetime, loops: no pandas, no numpy): every row of the six 2014 files
and of the 2015 file is read, the date and hour are cut out of the text without a date parser, and every count in the audit, the pickups by weekday and hour, by weekday, by day, by month, by borough and month, by zone, and the summary
are recounted and compared with results/.

    ./venv/bin/python check.py
"""
import csv
import io
import math
import zipfile
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).parent
D, R = HERE / "data", HERE / "results"
MONTHS14 = ["apr", "may", "jun", "jul", "aug", "sep"]
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
BOX = (40.49, 40.92, -74.27, -73.68)
n_ok = 0


def same(label, got, want, rel=1e-9):
    global n_ok
    n_ok += 1
    want = float(want) if want not in ("", "nan") else float("nan")
    if math.isnan(want):
        assert math.isnan(got), f"{label}: recount {got} != results nan"
    else:
        assert abs(got - want) <= rel * max(1.0, abs(want)), f"{label}: recount {got} != results {want}"


def eq(label, got, want):
    global n_ok
    n_ok += 1
    assert got == want, f"{label}: recount {got!r} != results {want!r}"


def table(name):
    return list(csv.DictReader(open(R / f"{name}.csv")))


def main():
    aud = {r["check"]: r["value"] for r in table("audit")}
    def A(name, got):
        same(name, got, aud[name])
    wd_cache = {}
    def weekday(y, m, d):
        k = (y, m, d)
        if k not in wd_cache:
            wd_cache[k] = date(y, m, d).weekday()
        return wd_cache[k]
    # 2014
    hw, daily, monthly, total14, wrong, secs, dups, outside, blank, bases = Counter(), Counter(), Counter(), 0, 0, 0, 0, 0, 0, set()
    first = last = None
    for i, mname in enumerate(MONTHS14):
        seen = set(); n_m = 0
        with open(D / f"uber-raw-data-{mname}14.csv", newline="") as f:
            rd = csv.reader(f); next(rd)
            for row in rd:
                n_m += 1; dt, lat, lon, base = row
                if "" in row:
                    blank += 1
                dpart, tpart = dt.split(" "); mo, dy, yr = (int(x) for x in dpart.split("/")); hh, mi, ss = (int(x) for x in tpart.split(":"))
                key = (yr, mo, dy, hh, mi)
                if first is None or key < first:
                    first = key
                if last is None or key > last:
                    last = key
                if mo != 4 + i:
                    wrong += 1
                if ss != 0:
                    secs += 1
                if row_key := tuple(row):
                    if row_key in seen:
                        dups += 1
                    else:
                        seen.add(row_key)
                la, lo = float(lat), float(lon)
                if la < BOX[0] or la > BOX[1] or lo < BOX[2] or lo > BOX[3]:
                    outside += 1
                bases.add(base); hw[(weekday(yr, mo, dy), hh)] += 1; daily[(yr, mo, dy)] += 1; monthly[f"{yr}-{mo:02d}"] += 1
        A(f"2014 rows: {mname}", n_m); total14 += n_m
    A("2014 rows", total14); A("2014 first pickup", int("%04d%02d%02d%02d%02d" % first)); A("2014 last pickup", int("%04d%02d%02d%02d%02d" % last)); A("2014 rows in the wrong month's file", wrong); A("2014 rows with seconds other than 0", secs)
    A("2014 exact duplicate rows (same minute, place and base)", dups); A("2014 pickups outside the city box", outside); A("2014 base codes", len(bases)); A("2014 pickups with a blank field", blank)
    # the zone lookup (bare carriage returns as line endings)
    lk = {}
    with open(D / "taxi-zone-lookup.csv", newline="") as f:
        rd = csv.reader(f); next(rd)
        for row in rd:
            lk[int(row[0])] = (row[1], row[2])
    # 2015
    z = zipfile.ZipFile(D / "uber-raw-data-janjune-15.csv.zip"); total15, disp, noaff, missing, unknown, firstp, lastp = 0, set(), 0, 0, 0, None, None; zone, mborough, month15 = Counter(), Counter(), Counter()
    with io.TextIOWrapper(z.open("uber-raw-data-janjune-15.csv"), encoding="utf-8", newline="") as f:
        rd = csv.reader(f); next(rd)
        for dispatching, pdate, affiliated, loc in rd:
            total15 += 1; disp.add(dispatching); noaff += affiliated == ""; lid = int(loc)
            if firstp is None or pdate < firstp:
                firstp = pdate
            if lastp is None or pdate > lastp:
                lastp = pdate
            ym = pdate[:7]; month15[ym] += 1
            if lid not in lk:
                missing += 1; continue
            zone[lid] += 1; mborough[(ym, lk[lid][0])] += 1
            if lk[lid][0] == "Unknown":
                unknown += 1
    dig = lambda s: int(s[0:4] + s[5:7] + s[8:10] + s[11:13] + s[14:16])
    A("2015 rows", total15); A("2015 first pickup", dig(firstp)); A("2015 last pickup", dig(lastp)); A("2015 dispatching base codes", len(disp)); A("2015 pickups with no affiliated base", noaff); A("zone lookup rows", len(lk)); A("2015 zone ids missing from the lookup", missing)
    A("2015 pickups in zones the lookup calls Unknown", unknown); A("zone lookup: boroughs and other areas", len({b for b, _ in lk.values()}))
    # when
    days = Counter(); d0 = date(2014, 4, 1)
    while d0 <= date(2014, 9, 30):
        days[d0.weekday()] += 1; d0 += timedelta(days=1)
    for r in table("hour_weekday"):
        w = WEEKDAYS.index(r["weekday"]); h = int(r["hour"]); same("pickups", hw[(w, h)], r["pickups"]); same("days", days[w], r["days"]); same("per day", hw[(w, h)] / days[w], r["per_day"])
    for r in table("weekday"):
        w = WEEKDAYS.index(r["weekday"]); tot = sum(hw[(w, h)] for h in range(24)); same("weekday pickups", tot, r["pickups"]); same("weekday days", days[w], r["days"]); same("weekday per day", tot / days[w], r["per_day"])
    for r in table("daily_2014"):
        y, mo, dy = (int(x) for x in r["date"].split("-")); same(f"day {r['date']}", daily[(y, mo, dy)], r["pickups"]); eq("weekday name", r["weekday"], WEEKDAYS[weekday(y, mo, dy)])
    eq("days counted", len(daily), len(table("daily_2014")))
    mrows = table("monthly"); allm = {**{k: v for k, v in monthly.items()}, **{k: v for k, v in month15.items()}}
    for r in mrows:
        y, m = (int(x) for x in r["month"].split("-")); nd = (date(y + (m == 12), m % 12 + 1, 1) - date(y, m, 1)).days
        same(f"month {r['month']}", allm[r["month"]], r["pickups"]); same("days in month", nd, r["days"]); same("per day", allm[r["month"]] / nd, r["per_day"])
    eq("months counted", len(mrows), len(allm))
    # where
    for r in table("boroughs_2015"):
        c = mborough[(r["month"], r["Borough"])]; same(f"{r['month']} {r['Borough']}", c, r["pickups"]); same("share", c / sum(v for (mo_, _), v in mborough.items() if mo_ == r["month"]), r["share"])
    zr = table("zones_2015")
    for r in zr:
        lid = int(r["LocationID"]); same(f"zone {lid}", zone[lid], r["pickups"]); eq("zone name", r["Zone"], lk[lid][1]); eq("zone borough", r["Borough"], lk[lid][0]); same("zone share", zone[lid] / total15, r["share"])
    eq("zones with pickups", len(zr), sum(1 for v in zone.values() if v > 0))
    # summary
    sm = {r["key"]: r["value"] for r in table("summary")}
    def S(k, got):
        same("summary " + k, got, sm[k])
    wk = {h: sum(hw[(w, h)] for w in range(5)) / sum(days[w] for w in range(5)) for h in range(24)}; we = {h: sum(hw[(w, h)] for w in (5, 6)) / (days[5] + days[6]) for h in range(24)}
    wkp = max(range(24), key=lambda h: (wk[h], -h)); wep = max(range(24), key=lambda h: (we[h], -h)); bw = max(hw, key=lambda k: (hw[k] / days[k[0]], -k[0], -k[1]))
    S("pickups_2014", total14); S("pickups_2015", total15); S("weekday_peak_hour", wkp); S("weekday_peak_per_day", wk[wkp]); S("weekend_peak_hour", wep); S("weekend_peak_per_day", we[wep]); eq("busiest weekday hour", sm["busiest_weekday_hour"], f"{WEEKDAYS[bw[0]]} {bw[1]}")
    S("busiest_weekday_hour_per_day", hw[bw] / days[bw[0]]); S("weekday_peak_over_4am", wk[wkp] / wk[4]); S("weekday_4am_per_day", wk[4])
    bd = max(daily, key=lambda k: (daily[k], tuple(-x for x in k))); qd = min(daily, key=lambda k: (daily[k], k)); eq("busiest day", sm["busiest_day"], "%04d-%02d-%02d" % bd); S("busiest_day_pickups", daily[bd]); eq("quietest day", sm["quietest_day"], "%04d-%02d-%02d" % qd); S("quietest_day_pickups", daily[qd])
    S("growth_apr_sep_2014", monthly["2014-09"] / monthly["2014-04"] - 1); S("growth_jan_jun_2015", month15["2015-06"] / month15["2015-01"] - 1); S("per_day_growth_apr_sep_2014", (monthly["2014-09"] / 30) / (monthly["2014-04"] / 30) - 1); S("per_day_growth_jan_jun_2015", (month15["2015-06"] / 30) / (month15["2015-01"] / 31) - 1)
    man = sum(v for (m_, b), v in mborough.items() if b == "Manhattan"); S("manhattan_share_2015", man / total15)
    for mm, k in (("2015-01", "manhattan_share_jan_2015"), ("2015-06", "manhattan_share_jun_2015")):
        S(k, mborough[(mm, "Manhattan")] / month15[mm])
    top = sorted(zone, key=lambda k: (-zone[k], k)); eq("top zone", sm["top_zone"], lk[top[0]][1]); S("top_zone_share", zone[top[0]] / total15); S("top10_zones_share", sum(zone[k] for k in top[:10]) / total15); S("zones_with_pickups", len(top))
    print(f"check.py: {n_ok} recounted numbers agree with results/ (every row of the pickup files counted in plain Python)")


if __name__ == "__main__":
    main()
