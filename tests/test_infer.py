import pytest

from csvinfer import infer_schema, profile_csv


def test_clean_types():
    text = "id,price,active,day,name\n1,3.5,true,2026-01-02,alpha\n2,4.0,false,2026-02-03,beta\n"
    out = profile_csv(text)
    types = {column["name"]: column["type"] for column in out["schema"]}
    assert types == {"id": "integer", "price": "float", "active": "boolean",
                     "day": "date", "name": "string"}
    assert out["rows"] == 2 and out["columns"] == 5


def test_null_tokens_are_counted_not_typed():
    text = 'score\n10\nNA\n""\n30\n'
    out = profile_csv(text)
    column = out["schema"][0]
    assert column["type"] == "integer"
    assert column["nulls"] == 2
    assert column["min"] == 10.0 and column["max"] == 30.0


def test_mixed_column_falls_back_to_string_with_counts():
    text = "value\n1\n2\nthree\n"
    column = profile_csv(text)["schema"][0]
    assert column["type"] == "string"
    assert column["match_counts"]["integer"] == 2
    assert column["match_counts"]["string"] == 3


def test_quoted_commas_and_embedded_newlines():
    text = 'name,note\n"Smith, John","line one"\n"Doe, Jane","line two"\n'
    out = profile_csv(text)
    assert out["schema"][0]["type"] == "string"
    assert out["schema"][0]["distinct"] == 2


def test_booleans_do_not_swallow_integers():
    text = "flag\n0\n1\n0\n"
    column = profile_csv(text)["schema"][0]
    assert column["type"] == "integer"      # integer is checked before boolean


def test_empty_column_and_all_nulls():
    text = "a,b\n1,\n2,\n"
    out = profile_csv(text)
    assert out["schema"][1]["type"] == "empty"
    assert out["schema"][1]["nulls"] == 2


def test_dates_must_parse():
    text = "d\n2026-02-30\n"
    column = profile_csv(text)["schema"][0]
    assert column["type"] == "string"       # 30 February is not a date


def test_sampling_limits_the_rows_read():
    text = "x\n" + "\n".join(str(i) for i in range(100)) + "\n"
    out = profile_csv(text, sample_rows=10)
    assert out["rows"] == 10


def test_validation():
    with pytest.raises(ValueError):
        profile_csv("")
    with pytest.raises(ValueError):
        profile_csv("a,a\n1,2\n")
    with pytest.raises(ValueError):
        profile_csv("a,b\n1,2\n3\n")
    with pytest.raises(ValueError):
        profile_csv("a\n1\n", sample_rows=0)
    with pytest.raises(TypeError):
        profile_csv(None)
    with pytest.raises(ValueError):
        infer_schema([], ["a"])
