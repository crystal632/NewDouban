import uuid
import pytest
from bs4 import BeautifulSoup
from app import app
from db import get_db_connection


@pytest.fixture
def env():
    token = uuid.uuid4().hex[:12]
    names = [f"qa_{token}_a", f"qa_{token}_b"]

    app.config["TESTING"] = True

    a = app.test_client()
    b = app.test_client()

    with get_db_connection() as conn:
        movie = conn.execute("""
            SELECT id,title FROM movies
            ORDER BY id LIMIT 1
        """).fetchone()

    assert movie is not None

    try:
        yield a, b, names, movie
    finally:
        with get_db_connection() as conn:
            conn.execute("""
                DELETE FROM users
                WHERE username = ANY(%s)
            """, (names,))


def post(client, path, data=None, page="/"):
    response = client.get(page)
    assert response.status_code == 200

    with client.session_transaction() as sess:
        csrf = sess.get("_csrf")

    assert csrf

    payload = dict(data or {})
    payload["_csrf"] = csrf

    return client.post(path, data=payload)


def register(client, name):
    response = post(
        client, "/register",
        {
            "username": name,
            "nickname": name,
            "password": "TestPassword123"
        },
        page="/register"
    )
    assert response.status_code == 302

    with get_db_connection() as conn:
        row = conn.execute("""
            SELECT id,password_hash FROM users
            WHERE username=%s
        """, (name,)).fetchone()

    assert row
    assert row["password_hash"] != "TestPassword123"
    return row["id"]


def login(client, name):
    response = post(
        client, "/login",
        {
            "username": name,
            "password": "TestPassword123"
        },
        page="/login"
    )

    assert response.status_code == 302

    with client.session_transaction() as sess:
        assert sess.get("user_id")


def query(sql, params=()):
    with get_db_connection() as conn:
        return conn.execute(sql, params).fetchone()


def test_home_search_filter(env):
    a, b, names, movie = env

    assert a.get("/").status_code == 200

    response = a.get("/", query_string={
        "q": movie["title"]
    })

    assert response.status_code == 200
    assert movie["title"] in response.get_data(as_text=True)

    tag = query("""
        SELECT t.name FROM tags t
        JOIN movie_tags mt ON mt.tag_id=t.id
        WHERE mt.movie_id=%s LIMIT 1
    """, (movie["id"],))

    assert tag

    response = a.get("/", query_string={
        "tag": tag["name"]
    })

    assert response.status_code == 200
    assert movie["title"] in response.get_data(as_text=True)


def test_movie_detail_and_ranking(env):
    a, b, names, movie = env

    response = a.get(f"/movie/{movie['id']}")

    assert response.status_code == 200
    assert "评分分布" in response.get_data(as_text=True)
    assert a.get("/ranking").status_code == 200


def test_register_login_logout(env):
    a, b, names, movie = env

    uid = register(a, names[0])
    login(a, names[0])

    with a.session_transaction() as sess:
        assert sess["user_id"] == uid

    response = post(a, "/logout")
    assert response.status_code == 302

    with a.session_transaction() as sess:
        assert not sess.get("user_id")


def test_rating_crud(env):
    a, b, names, movie = env

    uid = register(a, names[0])
    login(a, names[0])

    mid = movie["id"]
    path = f"/movie/{mid}/activity"

    before = query("""
        SELECT rating_count FROM movie_rating_stats
        WHERE movie_id=%s
    """, (mid,))["rating_count"]

    for rating in [5, 3]:
        response = post(a, path, {
            "action": "rating",
            "rating": rating
        })

        assert response.status_code == 302

        row = query("""
            SELECT rating FROM ratings
            WHERE user_id=%s AND movie_id=%s
        """, (uid, mid))

        assert row["rating"] == rating

    after = query("""
        SELECT rating_count FROM movie_rating_stats
        WHERE movie_id=%s
    """, (mid,))["rating_count"]

    assert after == before + 1

    response = post(a, path, {
        "action": "rating", "rating": 6
    })

    assert response.status_code == 400

    assert post(a, path, {
        "action": "delete_rating"
    }).status_code == 302

    assert query("""
        SELECT id FROM ratings
        WHERE user_id=%s AND movie_id=%s
    """, (uid, mid)) is None


def test_review_crud(env):
    a, b, names, movie = env

    uid = register(a, names[0])
    login(a, names[0])

    mid = movie["id"]
    path = f"/movie/{mid}/activity"

    for content in ["测试短评", "修改后的测试短评"]:
        assert post(a, path, {
            "action": "review",
            "content": content
        }).status_code == 302

        row = query("""
            SELECT content FROM reviews
            WHERE user_id=%s AND movie_id=%s
        """, (uid, mid))

        assert row["content"] == content

    assert post(a, path, {
        "action": "delete_review"
    }).status_code == 302

    assert query("""
        SELECT id FROM reviews
        WHERE user_id=%s AND movie_id=%s
    """, (uid, mid)) is None


def test_watch_status(env):
    a, b, names, movie = env

    uid = register(a, names[0])
    login(a, names[0])

    mid = movie["id"]
    path = f"/movie/{mid}/activity"

    for status in [
        "want_to_watch", "watching", "watched"
    ]:
        assert post(a, path, {
            "action": "status",
            "status": status
        }).status_code == 302

        row = query("""
            SELECT status FROM watch_status
            WHERE user_id=%s AND movie_id=%s
        """, (uid, mid))

        assert row["status"] == status

    assert a.get(f"/user/{uid}").status_code == 200


def test_review_like_unlike(env):
    a, b, names, movie = env

    uid = register(a, names[0])
    uid2 = register(b, names[1])

    login(a, names[0])
    login(b, names[1])

    mid = movie["id"]

    assert post(a, f"/movie/{mid}/activity", {
        "action": "review",
        "content": "点赞测试"
    }).status_code == 302

    rid = query("""
        SELECT id FROM reviews
        WHERE user_id=%s AND movie_id=%s
    """, (uid, mid))["id"]

    path = f"/review/{rid}/like"

    for _ in range(2):
        assert post(b, path, {
            "action": "like"
        }).status_code == 302

    assert query("""
        SELECT like_count FROM review_like_stats
        WHERE review_id=%s
    """, (rid,))["like_count"] == 1

    assert post(a, path, {
        "action": "like"
    }).status_code == 400

    assert post(b, path, {
        "action": "unlike"
    }).status_code == 302

    assert query("""
        SELECT like_count FROM review_like_stats
        WHERE review_id=%s
    """, (rid,))["like_count"] == 0


def test_collection_crud_and_permission(env):
    a, b, names, movie = env

    uid = register(a, names[0])
    register(b, names[1])

    login(a, names[0])
    login(b, names[1])

    assert post(a, "/collections", {
        "name": "测试电影清单",
        "description": "自动化测试"
    }).status_code == 302

    cid = query("""
        SELECT id FROM collections
        WHERE user_id=%s AND name=%s
    """, (uid, "测试电影清单"))["id"]

    path = f"/collection/{cid}/manage"

    assert post(a, path, {
        "action": "add",
        "movie_id": movie["id"],
        "recommendation": "值得观看"
    }).status_code == 302

    assert query("""
        SELECT recommendation FROM collection_items
        WHERE collection_id=%s AND movie_id=%s
    """, (cid, movie["id"]))["recommendation"] == "值得观看"

    assert b.get(f"/collection/{cid}").status_code == 200

    assert post(b, path, {
        "action": "delete"
    }).status_code == 403

    assert post(a, path, {
        "action": "remove",
        "movie_id": movie["id"]
    }).status_code == 302

    assert query("""
        SELECT id FROM collection_items
        WHERE collection_id=%s
    """, (cid,)) is None

    assert post(a, path, {
        "action": "delete"
    }).status_code == 302

    assert query("""
        SELECT id FROM collections WHERE id=%s
    """, (cid,)) is None


def test_follow_and_feed(env):
    a, b, names, movie = env

    uid = register(a, names[0])
    uid2 = register(b, names[1])

    login(a, names[0])
    login(b, names[1])

    mid = movie["id"]

    assert post(a, f"/movie/{mid}/activity", {
        "action": "review",
        "content": "关注动态测试内容"
    }).status_code == 302

    for _ in range(2):
        assert post(b, f"/user/{uid}/follow", {
            "action": "follow"
        }).status_code == 302

    assert query("""
        SELECT COUNT(*) AS n FROM follows
        WHERE follower_id=%s AND following_id=%s
    """, (uid2, uid))["n"] == 1

    response = b.get("/feed")

    assert response.status_code == 200
    assert "关注动态测试内容" in response.get_data(as_text=True)

    assert post(b, f"/user/{uid2}/follow", {
        "action": "follow"
    }).status_code == 400

    assert post(b, f"/user/{uid}/follow", {
        "action": "unfollow"
    }).status_code == 302

    assert query("""
        SELECT id FROM follows
        WHERE follower_id=%s AND following_id=%s
    """, (uid2, uid)) is None


def test_csrf_and_login_required(env):
    a, b, names, movie = env

    path = f"/movie/{movie['id']}/activity"

    assert a.post(path, data={
        "action": "rating",
        "rating": 5
    }).status_code == 400

    response = post(a, path, {
        "action": "rating",
        "rating": 5
    })

    assert response.status_code == 302
    assert "/login" in response.location


def test_imported_accounts_disabled(env):
    a, b, names, movie = env

    user = query("""
        SELECT username FROM users
        WHERE password_hash='!' LIMIT 1
    """)

    assert user

    response = post(a, "/login", {
        "username": user["username"],
        "password": "anything"
    }, page="/login")

    assert response.status_code == 200

    with a.session_transaction() as sess:
        assert not sess.get("user_id")
