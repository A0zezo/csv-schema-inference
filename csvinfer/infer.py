"""Infer a column's type from a CSV sample, and be explicit when the evidence is mixed.

Types are tried from strictest to loosest: integer, float, boolean, ISO date, string. A column
falls back to string the moment one value does not fit, and the report keeps the counts so a
caller can see how close it was.
"""
from __future__ import annotations

import csv
import io
import re
from datetime import date

NULL_TOKENS = {"", "na", "n/a", "null", "none", "nan", "-"}
_INT_RE = re.compile(r"^[+-]?\d+$")
_FLOAT_RE = re.compile(r"^[+-]?(\d+\.\d*|\.\d+|\d+)([eE][+-]?\d+)?$")
_BOOL_TOKENS = {"true", "false", "yes", "no", "y", "n", "0", "1"}
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _is_null(value: str) -> bool:
    return value.strip().lower() in NULL_TOKENS


def _is_int(value: str) -> bool:
    return bool(_INT_RE.match(value.strip()))


def _is_float(value: str) -> bool:
    return bool(_FLOAT_RE.match(value.strip()))


def _is_bool(value: str) -> bool:
    return value.strip().lower() in _BOOL_TOKENS


def _is_date(value: str) -> bool:
    text = value.strip()
    if not _DATE_RE.match(text):
        return False
    try:
        date.fromisoformat(text)
    except ValueError:
        return False
    return True


CHECKS = (("integer", _is_int), ("float", _is_float), ("boolean", _is_bool),
          ("date", _is_date), ("string", lambda value: True))


def infer_schema(rows, headers):
    """Return one dict per column: name, type, nulls, distinct, and per-type match counts."""
    if not rows:
        raise ValueError("need at least one data row")
    if len(headers) != len(rows[0]):
        raise ValueError("header and row widths differ")
    columns = []
    for index, name in enumerate(headers):
        values = [row[index] for row in rows]
        non_null = [value for value in values if not _is_null(value)]
        counts = {type_name: sum(1 for value in non_null if check(value))
                  for type_name, check in CHECKS}
        chosen = "string"
        if not non_null:
            chosen = "empty"
        else:
            for type_name, _ in CHECKS:
                if counts[type_name] == len(non_null):
                    chosen = type_name
                    break
        entry = {
            "name": name,
            "type": chosen,
            "nulls": len(values) - len(non_null),
            "rows": len(values),
            "distinct": len(set(non_null)),
            "match_counts": counts,
        }
        if chosen in ("integer", "float"):
            numbers = [float(value) for value in non_null]
            entry["min"] = min(numbers)
            entry["max"] = max(numbers)
        elif chosen == "date":
            entry["min"] = min(non_null)
            entry["max"] = max(non_null)
        elif chosen == "string":
            entry["example"] = non_null[0] if non_null else ""
        columns.append(entry)
    return columns


def profile_csv(text: str, sample_rows: int | None = None):
    """Parse CSV text and infer the schema of its columns."""
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    reader = csv.reader(io.StringIO(text))
    rows = list(reader)
    if not rows:
        raise ValueError("the CSV is empty")
    headers = rows[0]
    if len(set(headers)) != len(headers):
        raise ValueError("duplicate column names")
    data = [row for row in rows[1:] if row]        # blank lines are not records
    widths = {len(row) for row in data}
    if len(widths) > 1:
        raise ValueError("rows have different numbers of fields")
    if sample_rows is not None:
        if sample_rows < 1:
            raise ValueError("sample_rows must be at least 1")
        data = data[:sample_rows]
    return {
        "columns": len(headers),
        "rows": len(data),
        "schema": infer_schema(data, headers),
    }
