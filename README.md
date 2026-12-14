# csv-schema-inference

Infer column types from CSV text: integer, float, boolean, ISO date or string, with null counts,
distinct counts and the per-type match counts that explain the decision. A single value that does not
fit drops the column to string, and the report shows how close it was.

## Layout

```
csvinfer/infer.py    profile_csv, infer_schema, the type checks, null handling
tests/test_infer.py  9 tests: clean types, nulls, mixed columns, quoted commas, ragged rows
demo.py             the runs whose output is below
```

## Run it

```
pip install -r requirements.txt
python demo.py
python -m pytest -q
```

## Real output

`python demo.py`:

```
500 rows, 6 columns

column         type  nulls  distinct                    detail
id          integer      0       500              1.0 to 500.0
price         float      0       499             1.13 to 499.4
active      boolean      0         2                          
created        date      0       249  2026-01-01 to 2026-12-27
note         string    166         2                 e.g. fast
code         string      0         3                   e.g. A1

what made each decision, for the column that needed it
  note   string   integer 0/334, float 0/334, boolean 0/334, date 0/334, string 334/334
  code   string   integer 0/500, float 0/500, boolean 0/500, date 0/500, string 500/500

a column that is 99 percent integers still becomes a string
  type string, integer matches 99 of 100

sampling the first rows is cheaper and can change the answer
  full file:   string
  first 50:    integer
```

`python -m pytest -q`:

```
9 passed in 0.01s
```

## What the numbers say

- The six-column sample types as expected: integer, float, boolean, date, string, string. The `note`
  column has 166 nulls out of 500, all matching the null tokens, and still types as string with 334
  real values.
- The `code` column is all strings because its values are short alphanumeric codes, and the report
  shows zero integer, float, boolean and date matches, which is the evidence a reader needs.
- A column that is 99 integers and one `oops` becomes a string, with `integer 99 of 100` in the
  counts. The alternative, silently dropping the bad value, is how type inference loses data.
- Sampling changes the answer: a file with 50 integers then 50 words types as string in full and as
  integer when only the first 50 rows are read. That is why the row count is reported with the
  schema.

## Limits

- Five types and ISO dates only. No timestamps with times or zones, no thousands separators, no
  currency symbols, no locales, no scientific-notation edge cases beyond a plain float pattern.
- A column is all-or-nothing: one bad value makes it a string, with no percentage threshold.
- Null tokens are a fixed list, and a blank line is skipped rather than counted as a null row.
- The parser uses the csv module's defaults, so unusual quoting or embedded delimiters need
  configuration that is not exposed.
