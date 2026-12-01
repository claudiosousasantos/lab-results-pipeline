# Lab Results Pipeline

A Python script that merges clinical lab results from two laboratories that report in different formats, cleans them, standardizes the units, flags abnormal and critical values, and compares how quickly each lab reports.

## How it works
1. **Flatten both feeds into one table.** Lab A sends nested orders with a list of tests, and Lab B sends flat records with different field names and one-letter status codes (`F`, `P`, `C`, `X`), which are mapped to final, preliminary, corrected, and cancelled
2. **Clean in layers:** remove cancelled results, remove exact duplicates, and keep only the latest result per order and test, so a correction replaces the original. A count is printed at each step so nothing disappears silently
3. **Parse messy values:** numbers arrive as text, some carry a `>` or `<` qualifier, and some aren't numbers at all (`HEMOLYZED`)
4. **Standardize units** using a reference table keyed by LOINC code (the standard code system for lab tests), with conversion factors: glucose mmol/L to mg/dL, creatinine µmol/L to mg/dL, hemoglobin g/L to g/dL
5. **Flag every result** from most to least severe: CRITICAL LOW/HIGH, LOW, HIGH, NORMAL, or NO VALUE
6. **Report:** critical results, tests needing a re-collect, and turnaround time per lab (collection to result), including orders slower than 4 hours
7. Builds a patient view in standard units and exports the clean table to CSV

## Example results (sample data)

21 results received: 1 cancelled, 3 duplicates, 1 replaced by a later result, 16 kept.

| Flag | Count |
|------|-------|
| NORMAL | 8 |
| HIGH | 3 |
| LOW | 1 |
| CRITICAL (2 low, 1 high) | 3 |
| NO VALUE | 1 |

- **Critical results:** patient P003 has glucose 35 mg/dL and hemoglobin 6.5 g/dL (both critical low), and P008 has potassium 6.8 mmol/L (critical high, preliminary)
- **Re-collect:** P004 potassium, because the sample was hemolyzed
- **Unit conversion examples:** Lab B glucose 5.4 mmol/L becomes 97.29 mg/dL, creatinine 75 µmol/L becomes 0.85 mg/dL, and hemoglobin 105 g/L becomes 10.5 g/dL
- **Turnaround time:** Lab A averages 135 minutes (slowest 330), and Lab B averages 73.8 minutes (slowest 90)
- **Slow order:** O-1003 from Lab A took 5.5 hours, and it's the order with the two critical results

## How to run
```bash
python lab_results_pipeline.py
```
This creates `lab_results_clean.csv` in the same folder when run.

## What I learned
- Why lab data needs standardizing: different labs use different formats, codes, and units for the same test
- Merging a nested feed and a flat feed with different field names into one schema
- Cleaning in separate steps (`drop_duplicates`, then `sort_values` plus `groupby().tail(1)`) and printing a count after each
- Writing a parsing helper that returns two things (a number and a qualifier) and uses `try/except ValueError` for text that isn't a number
- Joining a reference table with `pd.merge(how="left")`
- Using a dictionary keyed by a pair (test, unit) with `.get()` and a default for conversion factors
- Writing row-by-row rules with `.apply(axis=1)`, checking the most severe cases first
- Calculating turnaround time from timestamps, and excluding corrected results so late corrections don't inflate it
- Using `pivot_table` to build a one-row-per-patient view

## Limitations
- **Educational only, not for clinical use.** All data is simulated, and real lab data is protected health information.
- The reference ranges and critical limits are illustrative and the same for everyone. Real ranges vary by age, sex, and lab (hemoglobin, for example, differs between men and women).
- The `>` and `<` qualifiers are separated from the value but not used in the flags yet, so a result like `>1000` is treated as exactly 1000.
- Keeping only the latest result means a correction replaces the original without leaving a record of the change.
- A unit or test code missing from the reference tables shows up as NO VALUE.
- Preliminary results are flagged like final ones. The status column shows which is which.

## Dependencies
Requires pandas and NumPy:
```bash
pip install pandas numpy
```
