from app import app
from db import get_db_connection


def test_analytics_page():
    client = app.test_client()
    response = client.get("/analytics")
    assert response.status_code == 200
    assert "数据洞察中心" in response.get_data(as_text=True)


def test_recommend_cold_start():
    client = app.test_client()
    response = client.get("/recommend")
    assert response.status_code == 200
    assert "推荐算法原理" in response.get_data(as_text=True)


def test_rating_distribution_consistency():
    with get_db_connection() as conn:
        row = conn.execute("""
            SELECT
                COALESCE(SUM(rating_count),0) AS total,
                COALESCE(SUM(
                    stars_1+stars_2+stars_3+stars_4+stars_5
                ),0) AS distribution
            FROM movie_rating_stats
        """).fetchone()

        assert row["total"] == row["distribution"]


def test_genre_statistics_consistency():
    with get_db_connection() as conn:
        row = conn.execute("""
            SELECT COUNT(*) AS total
            FROM movie_tags
        """).fetchone()

        grouped = conn.execute("""
            SELECT COALESCE(SUM(n),0) AS total
            FROM (
                SELECT tag_id,COUNT(*) AS n
                FROM movie_tags GROUP BY tag_id
            ) AS stats
        """).fetchone()

        assert row["total"] == grouped["total"]
