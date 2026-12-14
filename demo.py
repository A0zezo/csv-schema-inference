"""Infer a schema from CSV text, including the columns that refuse to be typed."""
import random

from csvinfer import profile_csv

rng = random.Random(0)
rows = ["id,price,active,created,note,code"]
for i in range(500):
    rows.append(",".join([
        str(i + 1),
        f"{rng.uniform(1, 500):.2f}",
        rng.choice(["true", "false"]),
        f"2026-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}",
        rng.choice(["fast", "slow", "NA"]),
        rng.choice(["A1", "B2", "C3", "A1"]),
    ]))
text = "\n".join(rows) + "\n"

out = profile_csv(text)
print(f"{out['rows']} rows, {out['columns']} columns")
print()
print(f"{'column':<10}{'type':>9}{'nulls':>7}{'distinct':>10}{'detail':>26}")
for column in out["schema"]:
    if "min" in column:
        detail = f"{column['min']} to {column['max']}"
    elif "example" in column:
        detail = f"e.g. {column['example']}"
    else:
        detail = ""
    print(f"{column['name']:<10}{column['type']:>9}{column['nulls']:>7}{column['distinct']:>10}{detail:>26}")

print()
print("what made each decision, for the column that needed it")
for column in out["schema"]:
    if column["name"] in ("note", "code"):
        counts = ", ".join(f"{name} {count}/{column['rows'] - column['nulls']}"
                           for name, count in column["match_counts"].items())
        print(f"  {column['name']:<6} {column['type']:<8} {counts}")

print()
print("a column that is 99 percent integers still becomes a string")
mixed = "value\n" + "\n".join(["1"] * 99 + ["oops"]) + "\n"
column = profile_csv(mixed)["schema"][0]
print(f"  type {column['type']}, integer matches {column['match_counts']['integer']} of {column['rows']}")

print()
print("sampling the first rows is cheaper and can change the answer")
long_text = "value\n" + "\n".join(["1"] * 50 + ["text"] * 50) + "\n"
print(f"  full file:   {profile_csv(long_text)['schema'][0]['type']}")
print(f"  first 50:    {profile_csv(long_text, sample_rows=50)['schema'][0]['type']}")
