import re

from src.warehouse import item_pattern


def test_empty_keywords_match_everything():
    assert item_pattern([]) == ".*"
    assert item_pattern(["", "  "]) == ".*"


def test_keywords_are_uppercased_and_joined():
    assert item_pattern(["beras", "Telur"]) == "BERAS|TELUR"


def test_spaces_are_not_escaped():
    # DuckDB's RE2 engine rejects "\ ", which re.escape() would produce
    assert item_pattern(["minyak masak"]) == "MINYAK MASAK"


def test_regex_symbols_are_escaped():
    pattern = item_pattern(["SUSU (1L)"])
    assert re.search(pattern, "SUSU (1L) PEKAT")
    assert not re.search(pattern, "SUSU 1L")


def test_quotes_are_safe_inside_sql_literal():
    assert item_pattern(["LOTUS'S"]) == "LOTUS''S"
