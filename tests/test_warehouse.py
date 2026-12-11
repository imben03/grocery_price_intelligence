import re

from src.warehouse import MATCH_NOTHING, item_pattern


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


def test_exclusion_pattern_matches_nothing_when_empty():
    pattern = item_pattern([], if_empty=MATCH_NOTHING)
    assert not re.search(pattern, "SANTAN KELAPA JENAMA AYAM BRAND")


def test_exclusion_pattern_catches_false_matches():
    pattern = item_pattern(["SANTAN", "TEMBIKAI"], if_empty=MATCH_NOTHING)
    assert re.search(pattern, "SANTAN KELAPA JENAMA AYAM BRAND")
    assert re.search(pattern, "TEMBIKAI SUSU")
    assert not re.search(pattern, "AYAM BERSIH - STANDARD")
