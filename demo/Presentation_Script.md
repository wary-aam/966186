# Five-minute demonstration
The video uses synthetic narration over actual dashboard states. Each chapter lasts 15 seconds.

## 00:00:00 · Where should a city investigate first?
One ranking suggests Ahmedabad. A stricter comparison points to Delhi. This demonstration shows how reporting gaps change the decision, using historical measurements from twenty six Indian cities.

## 00:00:15 · Count only reported city-days
The archive contains twenty nine thousand five hundred and thirty one city-days. The air quality index exists for eighty four percent of them. Missing reports must never count as clean air.

## 00:00:30 · Read the ranking with its denominator
Poor plus means a reported index above two hundred. Ahmedabad leads at eighty one point nine percent. But only two thirds of its supplied days have an index.

## 00:00:45 · Apply the completeness check
Switch on the ninety percent completeness check for the ranking. Delhi now leads. The cards still describe the full selection, so the change comes from eligibility alone.

## 00:01:00 · Select Delhi and compare seasons
Click Delhi in the ranking. Its monthly history and season breakdown change together. Winter reached ninety four point three percent Poor plus, compared with twenty six point six percent in monsoon.

## 00:01:15 · Inspect winter in Delhi
Select Winter on the seasonal chart. Four hundred and eighty two of five hundred and eleven Delhi winter reports exceeded two hundred. The repeated peaks justify planning ahead of winter.

## 00:01:30 · Check how much evidence is missing
Reset the filters. The band chart keeps missing days separate. The monthly line also makes a useful warning visible. The first peak represents only thirty four reported city-days.

## 00:01:45 · Which pollutant crossed its limit most often?
Open Pollutants. P M ten exceeds its daily limit on forty seven percent of measured days. P M two point five crosses its own limit on thirty nine percent.

## 00:02:00 · Select PM10 to update the evidence
Choose the P M ten bar. The fourth card, seasonal grid and distribution now use that pollutant. A blank cell means the measurements needed for the rate are unavailable.

## 00:02:15 · Use the same days for both particles
On three thousand two hundred and sixty six Poor plus days, both particles were measured. Both limits were exceeded together on ninety percent of those days. Adding the two rates would double count them.

## 00:02:30 · Connect a heatmap cell to the cards
Select the Delhi winter cell. The city and season controls update together. Export the selected city-days to verify the denominators. A daily threshold comparison cannot establish annual site compliance.

## 00:02:45 · Open a flagged date
Reset and inspect the review chart. Five hundred and forty three values exceed the official range. Forty other readings are unusually high compared with their own city's history.

## 00:03:00 · Investigate the source fields
On February nineteenth, twenty eighteen, Ahmedabad reports an index of two thousand forty nine. Nitric oxide and carbon monoxide show exactly the same number despite different units. This deserves a source check.

## 00:03:15 · Move from the map to monitoring stations
Open the geographic view. The map shows approximate city centres. Colour represents the Poor plus share. The neighbouring chart adds municipal population for fourteen cities with matched census records.

## 00:03:30 · Find the local evidence in Delhi
Select Delhi. Punjabi Bagh station, D L zero two eight, leads the eligible stations. It reports seventy nine percent Poor plus over fourteen hundred and seventy two station-days.

## 00:03:45 · Follow one station over time
Click the station identifier to see its monthly pattern. Station readings are a separate series. Joining every station row directly to a city-day would multiply observations and distort the city ranking.

## 00:04:00 · Challenge the top-ranked city
In Evidence lab, compare the two source fields. They match on ninety four percent of paired Ahmedabad days. Across the other cities, only five pairs match. Verify the original logs before assigning blame.

## 00:04:15 · Does the seasonal finding survive?
Remove Ahmedabad and all readings above five hundred in this scenario. The winter rate remains forty percent versus six percent in monsoon. The seasonal priority survives both checks.

## 00:04:30 · Test a model against a simple rule
We trained a small decision tree through twenty eighteen and tested it on twenty nineteen. At the default threshold its F one score narrowly trails repeating yesterday. Almost all split importance comes from yesterday's index.

## 00:04:45 · Make the trade-off explicit
Lowering the threshold catches more Poor plus days but produces four hundred and fifty false flags. Keep the simple benchmark, investigate the source records, and prepare monitoring teams before winter.
