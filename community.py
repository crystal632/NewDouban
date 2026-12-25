from flask import (
    request, session, redirect, url_for,
    render_template, abort, flash
)
from db import get_db_connection


def register_community(app, login_required):

    @app.post("/movie/<int:mid>/activity")
    @login_required
    def activity(mid):
        uid = session["user_id"]
        action = request.form.get("action")
        with get_db_connection() as conn:
            if not conn.execute(
                "SELECT id FROM movies WHERE id=%s", (mid,)
            ).fetchone():
                abort(404)

            if action == "status":
                status = request.form.get("status")
                if status not in (
                    "want_to_watch", "watching", "watched"
                ):
                    abort(400)
                conn.execute("""
                    INSERT INTO watch_status
                    (user_id,movie_id,status)
                    VALUES (%s,%s,%s)
                    ON CONFLICT (user_id,movie_id)
                    DO UPDATE SET status=EXCLUDED.status,
                    updated_at=NOW()
                """, (uid, mid, status))

            elif action == "rating":
                rating = request.form.get("rating", type=int)
                if rating not in range(1, 6):
                    abort(400)
                conn.execute("""
                    INSERT INTO ratings
                    (user_id,movie_id,rating)
                    VALUES (%s,%s,%s)
                    ON CONFLICT (user_id,movie_id)
                    DO UPDATE SET rating=EXCLUDED.rating,
                    updated_at=NOW()
                """, (uid, mid, rating))

            elif action == "review":
                content = request.form.get("content", "").strip()
                if not content or len(content) > 2000:
                    abort(400)
                conn.execute("""
                    INSERT INTO reviews
                    (user_id,movie_id,content)
                    VALUES (%s,%s,%s)
                    ON CONFLICT (user_id,movie_id)
                    DO UPDATE SET content=EXCLUDED.content,
                    updated_at=NOW()
                """, (uid, mid, content))

            elif action in (
                "delete_rating", "delete_review", "delete_status"
            ):
                table = {
                    "delete_rating": "ratings",
                    "delete_review": "reviews",
                    "delete_status": "watch_status"
                }[action]
                conn.execute(
                    f"DELETE FROM {table} "
                    "WHERE user_id=%s AND movie_id=%s",
                    (uid, mid)
                )
            else:
                abort(400)

        flash("操作成功")
        return redirect(url_for("movie_detail", movie_id=mid))

    @app.post("/review/<int:rid>/like")
    @login_required
    def like_review(rid):
        uid = session["user_id"]
        with get_db_connection() as conn:
            review = conn.execute("""
                SELECT * FROM reviews WHERE id=%s
            """, (rid,)).fetchone()

            if not review:
                abort(404)
            if review["user_id"] == uid:
                abort(400)

            if request.form.get("action") == "unlike":
                conn.execute("""
                    DELETE FROM review_likes
                    WHERE user_id=%s AND review_id=%s
                """, (uid, rid))
            else:
                conn.execute("""
                    INSERT INTO review_likes
                    (user_id,review_id) VALUES (%s,%s)
                    ON CONFLICT DO NOTHING
                """, (uid, rid))

        return redirect(url_for(
            "movie_detail", movie_id=review["movie_id"]
        ))

    @app.route("/collections", methods=["GET", "POST"])
    def collections():
        uid = session.get("user_id")

        with get_db_connection() as conn:
            if request.method == "POST":
                if not uid:
                    return redirect(url_for("login"))

                name = request.form.get("name", "").strip()
                description = request.form.get(
                    "description", ""
                ).strip()

                if not name or len(name) > 100:
                    abort(400)

                conn.execute("""
                    INSERT INTO collections
                    (user_id,name,description)
                    VALUES (%s,%s,%s)
                    ON CONFLICT (user_id,name) DO NOTHING
                """, (uid, name, description))

                return redirect(url_for("collections"))

            rows = conn.execute("""
                SELECT c.*,u.nickname,
                    COUNT(ci.id) AS movie_count
                FROM collections c
                JOIN users u ON u.id=c.user_id
                LEFT JOIN collection_items ci
                    ON ci.collection_id=c.id
                GROUP BY c.id,u.nickname
                ORDER BY c.created_at DESC
            """).fetchall()

        return render_template(
            "collections.html", collections=rows
        )

    @app.route("/collection/<int:cid>")
    def collection_detail(cid):
        with get_db_connection() as conn:
            collection = conn.execute("""
                SELECT c.*,u.nickname
                FROM collections c
                JOIN users u ON u.id=c.user_id
                WHERE c.id=%s
            """, (cid,)).fetchone()

            if not collection:
                abort(404)

            items = conn.execute("""
                SELECT ci.*,m.title
                FROM collection_items ci
                JOIN movies m ON m.id=ci.movie_id
                WHERE ci.collection_id=%s
            """, (cid,)).fetchall()

            movies = conn.execute("""
                SELECT id,title FROM movies ORDER BY title
            """).fetchall()

        return render_template(
            "collection.html",
            collection=collection,
            items=items,
            movies=movies
        )

    @app.post("/collection/<int:cid>/manage")
    @login_required
    def collection_manage(cid):
        uid = session["user_id"]
        action = request.form.get("action")
        mid = request.form.get("movie_id", type=int)

        with get_db_connection() as conn:
            row = conn.execute("""
                SELECT id FROM collections
                WHERE id=%s AND user_id=%s
            """, (cid, uid)).fetchone()

            if not row:
                abort(403)

            if action == "delete":
                conn.execute(
                    "DELETE FROM collections WHERE id=%s",
                    (cid,)
                )
                return redirect(url_for("collections"))

            if action == "add":
                if not conn.execute(
                    "SELECT id FROM movies WHERE id=%s",
                    (mid,)
                ).fetchone():
                    abort(400)

                conn.execute("""
                    INSERT INTO collection_items
                    (collection_id,movie_id,recommendation)
                    VALUES (%s,%s,%s)
                    ON CONFLICT (collection_id,movie_id)
                    DO UPDATE SET
                    recommendation=EXCLUDED.recommendation
                """, (
                    cid, mid,
                    request.form.get("recommendation", "")
                ))

            elif action == "remove":
                conn.execute("""
                    DELETE FROM collection_items
                    WHERE collection_id=%s AND movie_id=%s
                """, (cid, mid))
            else:
                abort(400)

        return redirect(url_for(
            "collection_detail", cid=cid
        ))

    @app.route("/users")
    def users():
        with get_db_connection() as conn:
            rows = conn.execute("""
                SELECT id,username,nickname
                FROM users
                WHERE password_hash <> '!'
                ORDER BY id
            """).fetchall()

        return render_template("users.html", users=rows)

    @app.route("/user/<int:uid>")
    def profile(uid):
        with get_db_connection() as conn:
            user = conn.execute("""
                SELECT id,username,nickname,created_at
                FROM users
                WHERE id=%s AND password_hash <> '!'
            """, (uid,)).fetchone()

            if not user:
                abort(404)

            ratings = conn.execute("""
                SELECT r.*,m.title FROM ratings r
                JOIN movies m ON m.id=r.movie_id
                WHERE r.user_id=%s
                ORDER BY r.updated_at DESC
            """, (uid,)).fetchall()

            reviews = conn.execute("""
                SELECT r.*,m.title FROM reviews r
                JOIN movies m ON m.id=r.movie_id
                WHERE r.user_id=%s
                ORDER BY r.updated_at DESC
            """, (uid,)).fetchall()

            statuses = conn.execute("""
                SELECT w.*,m.title FROM watch_status w
                JOIN movies m ON m.id=w.movie_id
                WHERE w.user_id=%s
            """, (uid,)).fetchall()

            followers = conn.execute("""
                SELECT u.id,u.nickname FROM follows f
                JOIN users u ON u.id=f.follower_id
                WHERE f.following_id=%s
            """, (uid,)).fetchall()

            following = conn.execute("""
                SELECT u.id,u.nickname FROM follows f
                JOIN users u ON u.id=f.following_id
                WHERE f.follower_id=%s
            """, (uid,)).fetchall()

            followed = conn.execute("""
                SELECT 1 FROM follows
                WHERE follower_id=%s AND following_id=%s
            """, (session.get("user_id"), uid)).fetchone()

        return render_template(
            "profile.html", user=user, ratings=ratings,
            reviews=reviews, statuses=statuses,
            followers=followers, following=following,
            followed=followed
        )

    @app.post("/user/<int:uid>/follow")
    @login_required
    def follow(uid):
        me = session["user_id"]
        if me == uid:
            abort(400)

        with get_db_connection() as conn:
            if not conn.execute("""
                SELECT id FROM users
                WHERE id=%s AND password_hash <> '!'
            """, (uid,)).fetchone():
                abort(404)

            if request.form.get("action") == "unfollow":
                conn.execute("""
                    DELETE FROM follows
                    WHERE follower_id=%s AND following_id=%s
                """, (me, uid))
            else:
                conn.execute("""
                    INSERT INTO follows
                    (follower_id,following_id)
                    VALUES (%s,%s)
                    ON CONFLICT DO NOTHING
                """, (me, uid))

        return redirect(url_for("profile", uid=uid))

    @app.route("/feed")
    @login_required
    def feed():
        uid = session["user_id"]

        with get_db_connection() as conn:
            rows = conn.execute("""
                SELECT u.nickname,m.title,m.id AS movie_id,
                    '评分' AS kind,
                    r.rating::text AS content,
                    r.updated_at
                FROM ratings r
                JOIN follows f ON f.following_id=r.user_id
                JOIN users u ON u.id=r.user_id
                JOIN movies m ON m.id=r.movie_id
                WHERE f.follower_id=%s

                UNION ALL

                SELECT u.nickname,m.title,m.id,
                    '短评',r.content,r.updated_at
                FROM reviews r
                JOIN follows f ON f.following_id=r.user_id
                JOIN users u ON u.id=r.user_id
                JOIN movies m ON m.id=r.movie_id
                WHERE f.follower_id=%s

                ORDER BY updated_at DESC
                LIMIT 50
            """, (uid, uid)).fetchall()

        return render_template("feed.html", activities=rows)
