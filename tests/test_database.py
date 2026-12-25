import uuid
import pytest
from psycopg.errors import UniqueViolation, CheckViolation
from db import get_db_connection


@pytest.fixture
def conn():
    connection = get_db_connection()
    try:
        yield connection
    finally:
        connection.rollback()
        connection.close()


@pytest.fixture
def sample(conn):
    token = uuid.uuid4().hex

    users = []

    for i in range(2):
        row = conn.execute("""
            INSERT INTO users
                (username, password_hash, nickname)
            VALUES (%s, %s, %s)
            RETURNING id
        """, (f"test_{token}_{i}", "test_hash", "测试用户")).fetchone()

        users.append(row["id"])

    movie = conn.execute("""
        INSERT INTO movies (title)
        VALUES (%s)
        RETURNING id
    """, (f"测试电影_{token}",)).fetchone()["id"]

    return users[0], users[1], movie


def test_connection(conn):
    assert conn.execute(
        "SELECT 1 AS result"
    ).fetchone()["result"] == 1


def test_tables(conn):
    rows = conn.execute("""
        SELECT tablename
        FROM pg_tables
        WHERE schemaname = 'public'
    """).fetchall()

    required = {
        "users", "movies", "tags", "movie_tags",
        "ratings", "reviews", "watch_status",
        "collections", "collection_items",
        "review_likes", "follows"
    }

    assert required.issubset(
        {r["tablename"] for r in rows}
    )


def test_duplicate_rating(conn, sample):
    u1, u2, movie = sample

    sql = """
        INSERT INTO ratings (user_id, movie_id, rating)
        VALUES (%s, %s, %s)
    """

    conn.execute(sql, (u1, movie, 5))

    with pytest.raises(UniqueViolation):
        conn.execute(sql, (u1, movie, 4))


def test_invalid_rating(conn, sample):
    u1, u2, movie = sample

    with pytest.raises(CheckViolation):
        conn.execute("""
            INSERT INTO ratings (user_id, movie_id, rating)
            VALUES (%s, %s, 6)
        """, (u1, movie))


def test_duplicate_like(conn, sample):
    u1, u2, movie = sample

    review = conn.execute("""
        INSERT INTO reviews (user_id, movie_id, content)
        VALUES (%s, %s, '测试短评')
        RETURNING id
    """, (u1, movie)).fetchone()["id"]

    sql = """
        INSERT INTO review_likes (user_id, review_id)
        VALUES (%s, %s)
    """

    conn.execute(sql, (u2, review))

    with pytest.raises(UniqueViolation):
        conn.execute(sql, (u2, review))


def test_duplicate_follow(conn, sample):
    u1, u2, movie = sample

    sql = """
        INSERT INTO follows (follower_id, following_id)
        VALUES (%s, %s)
    """

    conn.execute(sql, (u1, u2))

    with pytest.raises(UniqueViolation):
        conn.execute(sql, (u1, u2))


def test_self_follow(conn, sample):
    u1, u2, movie = sample

    with pytest.raises(CheckViolation):
        conn.execute("""
            INSERT INTO follows (follower_id, following_id)
            VALUES (%s, %s)
        """, (u1, u1))


def test_rating_statistics(conn, sample):
    u1, u2, movie = sample

    conn.execute("""
        INSERT INTO ratings (user_id, movie_id, rating)
        VALUES (%s, %s, 5), (%s, %s, 3)
    """, (u1, movie, u2, movie))

    sql = """
        SELECT * FROM movie_rating_stats
        WHERE movie_id = %s
    """

    row = conn.execute(sql, (movie,)).fetchone()

    assert row["average_rating"] == 4
    assert row["rating_count"] == 2
    assert row["stars_5"] == 1
    assert row["stars_3"] == 1

    conn.execute("""
        UPDATE ratings SET rating = 1
        WHERE user_id = %s AND movie_id = %s
    """, (u1, movie))

    row = conn.execute(sql, (movie,)).fetchone()

    assert row["average_rating"] == 2
    assert row["stars_1"] == 1
    assert row["stars_5"] == 0

    conn.execute("""
        DELETE FROM ratings
        WHERE user_id = %s AND movie_id = %s
    """, (u1, movie))

    row = conn.execute(sql, (movie,)).fetchone()

    assert row["average_rating"] == 3
    assert row["rating_count"] == 1
