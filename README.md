# When and where does New York take an Uber?

All the Uber pickups in FiveThirtyEight's New York City files, counted: 4,534,327 from April to September 2014 and 14,270,479 from January to June 2015. Four questions:
- are the files what they say they are (complete months, usable times, places that make sense);
- when are the pickups: which weekday, which hour, which days of the six months;
- where are they: on a map of 2014, and by borough and taxi zone in 2015;
- how fast did the service grow, month by month.

The questions follow GeeksforGeeks' "Uber Trips Data Analysis" (pickups by hour, day and month, and on a map), with the counts checked by a second, independent recount. The data is real, not a course file.

Build log: https://mrrishit909.github.io/projects/uber-nyc-pickups/

## Data

FiveThirtyEight, `uber-tlc-foil-response` (https://github.com/fivethirtyeight/uber-tlc-foil-response), folder `uber-trip-data`, pinned to commit c875c79 (14 October 2015). FiveThirtyEight obtained the data from the New York City Taxi & Limousine Commission (TLC) with a Freedom of Information Law request in 2015 and published it with its stories. The repository states no licence; the records are the TLC's public records, so this project cites the source, uses the data only to count, and publishes counts, never pickup rows.
2014: six monthly files with one row per pickup (date and time to the minute, latitude and longitude to four decimals, about 10 metres, and a TLC base code). 2015: one zipped file with one row per pickup (dispatching base, date and time, affiliated base, taxi zone id), and `taxi-zone-lookup.csv` (zone id to borough and zone name, with bare carriage returns as line endings). About 280 MB, so none of it is committed; `results/pull.json` has the URLs, row counts and checksums.

```
./venv/bin/pip install pandas numpy matplotlib certifi      # in a venv
./venv/bin/python download.py    # data/*
./venv/bin/python analyze.py     # results/*
./venv/bin/python check.py
./venv/bin/python charts.py
```

## Steps

1. **Download** the eight files, pinned to a commit, with their checksums.
2. **Audit.** Row counts per file; the first and last pickup; whether each 2014 row is in its own month's file; times to the minute; exact duplicate rows; pickups outside a box around the five boroughs (latitude 40.49 to 40.92, longitude -74.27 to -73.68); base codes; blank fields; and for 2015 the zone ids against the lookup.
3. **When.** 2014 pickups by weekday and hour of day, divided by the number of such weekdays (so "per day"), the totals for each weekday and each of the 183 days.
4. **How fast it grew, and where.** Pickups a day by month for both files (not compared across the two, which cover different months and different bases); 2015 pickups by borough and month and by zone, through the lookup; the 2014 pickups on a map.
5. **Check.** `check.py` reads every row of all seven pickup files in plain Python (the csv and zipfile modules and loops: no pandas, no numpy; the date and hour are cut out of the text, the weekday comes from the calendar) and recounts every number in results/: 2,111. Changing a month rule, the box, the duplicate rule, a weekday, a date slice or a summary formula makes it fail.
6. **Charts.**

## Results

- **The files, and three oddities.** 2014: April 564,516, May 652,435, June 663,844, July 796,121, August 829,275, September 1,028,136, 4,534,327 in all, each row inside its own month's file, from 1 April 2014, 00:00 to 30 September 2014, 22:59, and every time on the minute. 2015: 14,270,479 from 1 January 2015 to 30 June 2015, 23:59, all zone ids in the lookup. Oddities: 82,581 exact duplicate rows in 2014 (1.8%), kept because many rides can start at one curb in one minute; 29,749 2014 pickups outside the box (0.66%), kept in the counts; and 6,264 2015 pickups in zones the lookup calls Unknown, with 162,195 having no affiliated base. The 2014 files have 5 base codes and the 2015 file 8.
- **A growing service.** Pickups a day rose from 18,817 in April 2014 to 34,271 in September (+82.1%), and from 63,026 in January 2015 to 93,897 in June (+49.0%). There is nothing for October to December 2014, and the 2015 file has more bases, so the two years are not compared.
- **When: the week.** Averaged over April to September 2014, Thursday is the busiest weekday (29,044 pickups a day), then Friday (28,505); Sunday is the quietest (18,853) and Monday next (20,826). The busiest single day was 13 September (Saturday) with 43,205 pickups; the quietest was 26 May (Monday, Memorial Day) with 10,202.
- **When: the hour.** On weekdays the busiest hour is 17:00 to 18:00, with 1,999 pickups an hour, 6.2 times the 321 at 4 am; the busiest hour of any weekday is Thursday at 5 pm (2,181 an hour). At weekends the peak is 16:00 (1,472 an hour). The first hour of a Saturday and a Sunday, which is late Friday and Saturday night, has 1,063 and 1,265 pickups, against 294 on a Wednesday.
- **Where, 2014.** On the map of the 4,534,327 pickups Manhattan is the brightest, with western Brooklyn and Queens next, and the airports (JFK and LaGuardia) show as isolated bright spots; the grid of Manhattan's streets is visible.
- **Where, 2015.** 72.7% of pickups were in Manhattan. Its share was 74.7% in January, 75.9% in February and 70.9% in June (lowest in May, 70.0%); Brooklyn went from 15.9% to 17.1%, Queens from 8.2% to 10.2% and the Bronx from 1.2% to 1.7%. The busiest zone is Midtown Center (3.2%), then TriBeCa/Civic Center, Union Sq and East Village; the ten busiest zones hold 24.7% of pickups, out of 262 zones with any. JFK Airport has 2.0% and LaGuardia 1.9%.

## Not done, and caveats

- These are pickups only: there are no destinations, trip lengths or fares, and the files do not say what counts as a pickup or whether they hold every Uber pickup: they cover the TLC base codes they list (5 in 2014, 8 in 2015).
- The two years cannot be compared: the 2014 files cover April to September with 5 bases and the 2015 file January to June with 8, so growth is measured within each file only. The weekday and hour patterns are from 2014 alone.
- The times are presumably New York local time (the evening peak says so), but the files do not say. Weekday averages include holidays (Memorial Day, July 4 and Labor Day fall in the period); nothing is adjusted for holidays or weather.
- The busiest and quietest days are reported as they are: only Memorial Day is a calendar fact; nothing else is explained, because no weather or event data was used.
- The exact duplicates (82,581) cannot be told from separate rides at the same spot and minute, so they are counted. Pickups outside the city box (29,749) are real rows with places beyond the five boroughs or errors; they are in the counts and not on the maps.
- Zones are the taxi zones of the lookup; 6,264 pickups are in zones it calls Unknown. The four boroughs in the chart hold all but 0.09% of the 2015 pickups; Staten Island, Newark Airport (EWR) and Unknown make up the rest.
- The repository states no licence for the data: this is a portfolio project that cites the source and publishes only counts.
