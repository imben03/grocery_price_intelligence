from src.export_marts import sas_subset_sql


def test_sas_subset_uses_configured_limits():
    sql = sas_subset_sql(recent_months=6, top_items=25)
    assert "INTERVAL 6 MONTH" in sql
    assert "LIMIT 25" in sql
