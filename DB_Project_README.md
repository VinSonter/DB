# Salary Tracker Database: Denormalized vs. Normalized Schema Performance

Benchmarking how database schema design affects SQL query performance at scale, using SQLite and a synthetic salary-records dataset modeled on public university faculty salary disclosures.

## Overview

This project compares two ways of structuring the same dataset: a single flat table (denormalized) versus a fully normalized, multi-table relational schema. The same six queries are run against both designs across three dataset sizes (1MB, 10MB, and 100MB) to see how query execution time scales with data volume, and whether breaking the data into related tables actually pays off in practice.

## Dataset

A synthetic dataset of people who crossed a salary threshold in a given year, including their personal info, school, department, job, and earnings.

| Column | Description |
|---|---|
| `PersonID` / `PersonName` | Unique ID and name of the person |
| `SchoolID` / `SchoolName` / `SchoolCampus` | School the person is associated with, and its campus |
| `DepartmentID` / `DepartmentName` | Department within the school |
| `BirthDate` | Person's birth date |
| `StillWorking` | Whether the person is still in that job (`yes`/`no`) |
| `JobID` / `JobTitle` | Job identifier and title |
| `Earnings` / `EarningsYear` | Amount earned and the year it was earned |

## Schema Designs Compared

**Denormalized (midterm):** everything lives in one flat `salary_tracker` table with all 13 columns.

**Normalized (final):** the same data split into five related tables — `Persons`, `Schools`, `Departments`, `Jobs`, and `Earnings` — connected with primary and foreign keys, aimed at reducing redundancy.

## Queries Tested

```sql
SELECT PersonName, JobTitle, EarningsYear, MAX(Earnings) AS MaxEarnings
FROM salary_tracker WHERE BirthDate < '1975-01-01' AND Earnings > 130000
GROUP BY PersonName, JobTitle, EarningsYear ORDER BY MaxEarnings DESC;

SELECT PersonName, SchoolName FROM salary_tracker
WHERE Earnings > 400000 AND StillWorking = 'no';

SELECT PersonName FROM salary_tracker
WHERE JobTitle = 'Lecturer' AND SchoolName = 'University of Texas' AND StillWorking = 'no';

SELECT SchoolName, SchoolCampus, COUNT(*) AS ActiveFacultyCount FROM salary_tracker
WHERE StillWorking = 'yes' GROUP BY SchoolName, SchoolCampus ORDER BY ActiveFacultyCount DESC LIMIT 1;

SELECT PersonName, JobTitle, DepartmentName, SchoolName, MAX(Earnings) AS MostRecentEarnings
FROM salary_tracker WHERE PersonName = 'Vinayak Sonter'
GROUP BY PersonName, JobTitle, DepartmentName, SchoolName;

SELECT DepartmentName, AVG(Earnings) AS AverageEarnings FROM salary_tracker
GROUP BY DepartmentName ORDER BY AverageEarnings DESC LIMIT 1;
```

For the normalized schema, these same queries are rewritten on the fly to join across the five tables instead of hitting one flat table.

## Approach

For the denormalized version, each CSV is loaded directly into one flat table, and every query is run five times per file size with the average execution time recorded. For the normalized version, the same CSVs are loaded into the five-table schema, and each query is run once per file size after being rewritten as a join. Both versions produce per-query performance plots, and the normalized run additionally produces a combined plot showing all six queries side by side.

## Results

**Denormalized (midterm), execution time in seconds:**

| Query | 1MB | 10MB | 100MB |
|---|---|---|---|
| 1 | 0.008 | 0.167 | 0.833 |
| 2 | 0.001 | 0.012 | 0.083 |
| 3 | 0.001 | 0.011 | 0.060 |
| 4 | 0.001 | 0.010 | 0.053 |
| 5 | 0.001 | 0.005 | 0.040 |
| 6 | 0.001 | 0.013 | 0.250 |

**Normalized (final), execution time in seconds:**

| Query | 1MB | 10MB | 100MB |
|---|---|---|---|
| 1 | 0.025 | 0.045 | 0.175 |
| 2 | 0.010 | 0.025 | 0.005 |
| 3 | 0.020 | 0.045 | 0.120 |
| 4 | 0.020 | 0.040 | 0.110 |
| 5 | 0.015 | 0.035 | 0.015 |
| 6 | 0.025 | 0.070 | 0.175 |

At small file sizes, the normalized schema runs slightly slower on simple lookups due to join overhead. But at 100MB, the gap closes or reverses for the more complex, aggregation-heavy queries (notably the max-earnings and department-average queries), where normalization's reduced data redundancy starts to outweigh the join cost. The overall takeaway: schema design choice matters more as data scales, and normalization is the stronger option once queries get more complex or datasets get large, even though it adds a small amount of overhead for simple ones.

## Repository Structure

```
.
├── main.py          # loads data, runs both schema benchmarks, saves plots
├── queries.txt       # the six SQL queries tested
└── README.md
```

## Setup & Usage

```bash
git clone https://github.com/VinSonter/<repo-name>.git
cd <repo-name>
```

Update the dataset and query file paths inside `CONFIG` at the top of `main.py`, they're currently set to absolute paths from local development. Then run:

```bash
python main.py
```

This runs the denormalized benchmark first, then the normalized one, saving plots to `plots_midterm/` and `output_plots_final/`.

## Tech Stack

Python, `sqlite3`, `csv`, Matplotlib

## Author

Vinayak Sonter — MS Data Science, University of Massachusetts Dartmouth
