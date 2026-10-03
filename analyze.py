"""Steps 2-4: audit the pickup files, then ask when and where New York takes an Uber, and how fast it grew.

    ./venv/bin/python analyze.py
        -> results/audit.csv  hour_weekday.csv  weekday.csv  daily_2014.csv  monthly.csv  boroughs_2015.csv  zones_2015.csv  summary.csv

2014: 4,534,327 pickups, April to September, with the minute, a latitude and longitude (to four decimals, about 10 metres) and a TLC base code. 2015: 14,270,479 pickups, January to June, with the second, the dispatching and affiliated base codes
and a taxi zone id, which the zone lookup turns into a borough and a zone name. Pickups are counted, never sampled. "Per day" divides a count by the number of days it covers (for a weekday and hour, the number of such weekdays in April to September 2014).
The box that "inside the city" means for the audit is latitude 40.49 to 40.92 and longitude -74.27 to -73.68 (the five boroughs, with a margin).
"""
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent
D, R = HERE / "data", HERE / "results"
MONTHS14 = ["apr", "may", "jun", "jul", "aug", "sep"]
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
BOX = (40.49, 40.92, -74.27, -73.68)                # latitude low, high, longitude low, high
BOROUGHS = ["Manhattan", "Brooklyn", "Queens", "Bronx", "Staten Island", "EWR", "Unknown"]


def main():
    R.mkdir(exist_ok=True)
    audit = []
    def add(name, value):
        audit.append((name, value))
    frames = []
    for m in MONTHS14:
        f = pd.read_csv(D / f"uber-raw-data-{m}14.csv"); f["file"] = m; frames.append(f); add(f"2014 rows: {m}", len(f))
    U = pd.concat(frames, ignore_index=True); U["t"] = pd.to_datetime(U["Date/Time"], format="%m/%d/%Y %H:%M:%S")
    add("2014 rows", len(U)); add("2014 first pickup", int(U["t"].min().strftime("%Y%m%d%H%M"))); add("2014 last pickup", int(U["t"].max().strftime("%Y%m%d%H%M")))
    add("2014 rows in the wrong month's file", int((U["t"].dt.strftime("%b").str.lower() != U["file"]).sum())); add("2014 rows with seconds other than 0", int((U["t"].dt.second != 0).sum()))
    add("2014 exact duplicate rows (same minute, place and base)", int(U.duplicated(["Date/Time", "Lat", "Lon", "Base"]).sum()))
    outside = (U["Lat"] < BOX[0]) | (U["Lat"] > BOX[1]) | (U["Lon"] < BOX[2]) | (U["Lon"] > BOX[3]); add("2014 pickups outside the city box", int(outside.sum())); add("2014 base codes", int(U["Base"].nunique()))
    add("2014 pickups with a blank field", int(U[["Date/Time", "Lat", "Lon", "Base"]].isna().any(axis=1).sum()))
    z = zipfile.ZipFile(D / "uber-raw-data-janjune-15.csv.zip"); V = pd.read_csv(z.open("uber-raw-data-janjune-15.csv"), dtype={"Dispatching_base_num": "category", "Affiliated_base_num": "category"})
    V["t"] = pd.to_datetime(V["Pickup_date"], format="%Y-%m-%d %H:%M:%S"); Lk = pd.read_csv(D / "taxi-zone-lookup.csv")
    add("2015 rows", len(V)); add("2015 first pickup", int(V["t"].min().strftime("%Y%m%d%H%M"))); add("2015 last pickup", int(V["t"].max().strftime("%Y%m%d%H%M"))); add("2015 dispatching base codes", int(V["Dispatching_base_num"].nunique()))
    add("2015 pickups with no affiliated base", int(V["Affiliated_base_num"].isna().sum())); add("zone lookup rows", len(Lk)); add("2015 zone ids missing from the lookup", int((~V["locationID"].isin(Lk["LocationID"])).sum()))
    add("2015 pickups in zones the lookup calls Unknown", int(V["locationID"].isin(Lk.loc[Lk["Borough"] == "Unknown", "LocationID"]).sum())); add("zone lookup: boroughs and other areas", int(Lk["Borough"].nunique()))
    pd.DataFrame(audit, columns=["check", "value"]).to_csv(R / "audit.csv", index=False)

    # when (2014): pickups by weekday and hour, per day
    U["wd"] = U["t"].dt.dayofweek; U["hour"] = U["t"].dt.hour; days = pd.Series(pd.date_range("2014-04-01", "2014-09-30")).dt.dayofweek.value_counts().sort_index()
    hw = U.groupby(["wd", "hour"]).size().rename("pickups").reset_index(); hw["weekday"] = hw["wd"].map(dict(enumerate(WEEKDAYS))); hw["days"] = hw["wd"].map(days); hw["per_day"] = hw["pickups"] / hw["days"]
    hw[["weekday", "hour", "pickups", "days", "per_day"]].to_csv(R / "hour_weekday.csv", index=False)
    wt = hw.groupby("wd")[["pickups", "per_day"]].sum().reset_index(); wt["weekday"] = wt["wd"].map(dict(enumerate(WEEKDAYS))); wt["days"] = wt["wd"].map(days); wt[["weekday", "days", "pickups", "per_day"]].to_csv(R / "weekday.csv", index=False)
    dd = U.groupby(U["t"].dt.date).size().rename_axis("date").reset_index(name="pickups"); dd["weekday"] = pd.to_datetime(dd["date"]).dt.day_name(); dd.to_csv(R / "daily_2014.csv", index=False)

    # how fast it grew: monthly pickups, 2014 and 2015 (the files cover different months and different bases, so the two years are not compared directly)
    mo = pd.concat([U.groupby(U["t"].dt.to_period("M")).size(), V.groupby(V["t"].dt.to_period("M")).size()]).rename_axis("month").reset_index(name="pickups"); mo["days"] = mo["month"].map(lambda p: p.days_in_month); mo["per_day"] = mo["pickups"] / mo["days"]
    mo["month"] = mo["month"].astype(str); mo.to_csv(R / "monthly.csv", index=False)

    # where (2015): borough and zone from the zone id
    m = V[["t", "locationID"]].merge(Lk, left_on="locationID", right_on="LocationID", how="left"); m["month"] = m["t"].dt.to_period("M").astype(str)
    bm = m.groupby(["month", "Borough"]).size().rename("pickups").reset_index(); bm["share"] = bm["pickups"] / bm.groupby("month")["pickups"].transform("sum"); bm.to_csv(R / "boroughs_2015.csv", index=False)
    zn = m.groupby(["LocationID", "Zone", "Borough"]).size().rename("pickups").reset_index().sort_values(["pickups", "LocationID"], ascending=[False, True]); zn["share"] = zn["pickups"] / len(m); zn.to_csv(R / "zones_2015.csv", index=False)

    # summary
    wk = hw[hw["wd"] < 5].groupby("hour")["pickups"].sum() / days[:5].sum(); we = hw[hw["wd"] >= 5].groupby("hour")["pickups"].sum() / days[5:].sum(); peak = hw.sort_values(["per_day", "wd", "hour"], ascending=[False, True, True]).iloc[0]
    m14, m15 = mo[mo["month"].str.startswith("2014")].set_index("month"), mo[mo["month"].str.startswith("2015")].set_index("month")
    sm = {"pickups_2014": len(U), "pickups_2015": len(V), "weekday_peak_hour": int(wk.idxmax()), "weekday_peak_per_day": float(wk.max()), "weekend_peak_hour": int(we.idxmax()), "weekend_peak_per_day": float(we.max()),
          "busiest_weekday_hour": f"{peak['weekday']} {int(peak['hour'])}", "busiest_weekday_hour_per_day": float(peak["per_day"]), "weekday_peak_over_4am": float(wk.max() / wk[4]), "weekday_4am_per_day": float(wk[4]), "busiest_day": str(dd.sort_values(["pickups", "date"], ascending=[False, True]).iloc[0]["date"]), "busiest_day_pickups": int(dd["pickups"].max()),
          "quietest_day": str(dd.sort_values(["pickups", "date"]).iloc[0]["date"]), "quietest_day_pickups": int(dd["pickups"].min()), "growth_apr_sep_2014": float(m14.loc["2014-09", "pickups"] / m14.loc["2014-04", "pickups"] - 1),
          "growth_jan_jun_2015": float(m15.loc["2015-06", "pickups"] / m15.loc["2015-01", "pickups"] - 1), "per_day_growth_apr_sep_2014": float(m14.loc["2014-09", "per_day"] / m14.loc["2014-04", "per_day"] - 1),
          "per_day_growth_jan_jun_2015": float(m15.loc["2015-06", "per_day"] / m15.loc["2015-01", "per_day"] - 1), "manhattan_share_2015": float((m["Borough"] == "Manhattan").mean()),
          "manhattan_share_jan_2015": float(bm[(bm["month"] == "2015-01") & (bm["Borough"] == "Manhattan")]["share"].iloc[0]), "manhattan_share_jun_2015": float(bm[(bm["month"] == "2015-06") & (bm["Borough"] == "Manhattan")]["share"].iloc[0]),
          "top_zone": zn.iloc[0]["Zone"], "top_zone_share": float(zn.iloc[0]["share"]), "top10_zones_share": float(zn.head(10)["share"].sum()), "zones_with_pickups": len(zn)}
    pd.DataFrame(list(sm.items()), columns=["key", "value"]).to_csv(R / "summary.csv", index=False)
    for f in ("audit", "monthly", "boroughs_2015", "summary"):
        print("==", f); print(pd.read_csv(R / f"{f}.csv").round(4).to_string(index=False))
    print("== zones top 12"); print(pd.read_csv(R / "zones_2015.csv").head(12).round(4).to_string(index=False)); print("== busiest hour_weekday"); print(pd.read_csv(R / "hour_weekday.csv").sort_values("per_day", ascending=False).head(8).round(1).to_string(index=False))


if __name__ == "__main__":
    main()
