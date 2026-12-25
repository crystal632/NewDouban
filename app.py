import os
import secrets
import hmac
from functools import wraps

from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash, abort
)
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)
from psycopg.errors import UniqueViolation
from db import get_db_connection

app = Flask(__name__)
app.secret_key = os.environ["FLASK_SECRET_KEY"]

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax"
)


def login_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            flash("请先登录")
            return redirect(url_for("login"))
        return func(*args, **kwargs)
    return wrapper


@app.route("/")
def index():
    q = request.args.get("q", "").strip()
    tag = request.args.get("tag", "").strip()

    with get_db_connection() as conn:
        movies = conn.execute("""
            SELECT m.*, s.average_rating, s.rating_count
            FROM movies m
            JOIN movie_rating_stats s ON m.id = s.movie_id
            WHERE (
                m.title ILIKE %s
                OR COALESCE(m.director, '') ILIKE %s
            )
            AND (
                %s = '' OR EXISTS (
                    SELECT 1
                    FROM movie_tags mt
                    JOIN tags t ON t.id = mt.tag_id
                    WHERE mt.movie_id = m.id
                    AND t.name = %s
                )
            )
            ORDER BY m.id
        """, (f"%{q}%", f"%{q}%", tag, tag)).fetchall()

        tags = conn.execute("""
            SELECT * FROM tags ORDER BY name
        """).fetchall()

    return render_template(
        "index.html", movies=movies,
        tags=tags, q=q, selected_tag=tag
    )


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        nickname = request.form.get("nickname", "").strip()
        password = request.form.get("password", "")

        if (
            not username or len(username) > 50
            or not nickname or len(nickname) > 100
            or len(password) < 6
            or username.lower().startswith("imported_")
        ):
            flash("注册信息不合法，密码至少6位")
            return redirect(url_for("register"))

        try:
            with get_db_connection() as conn:
                conn.execute("""
                    INSERT INTO users
                    (username, password_hash, nickname)
                    VALUES (%s, %s, %s)
                """, (
                    username,
                    generate_password_hash(password),
                    nickname
                ))

        except UniqueViolation:
            flash("用户名已存在")
            return redirect(url_for("register"))

        flash("注册成功，请登录")
        return redirect(url_for("login"))

    return render_template("auth.html", mode="register")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        with get_db_connection() as conn:
            user = conn.execute("""
                SELECT * FROM users WHERE username = %s
            """, (username,)).fetchone()

        if (
            user
            and not user["username"].startswith("imported_")
            and user["password_hash"] != "!"
            and check_password_hash(
                user["password_hash"], password
            )
        ):
            session.clear()
            session["user_id"] = user["id"]
            session["nickname"] = user["nickname"]
            return redirect(url_for("index"))

        flash("用户名或密码错误")

    return render_template("auth.html", mode="login")


@app.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


@app.route("/movie/<int:movie_id>")
def movie_detail(movie_id):
    with get_db_connection() as conn:

        movie = conn.execute("""
            SELECT m.*, s.average_rating,
                   s.rating_count, s.stars_1,
                   s.stars_2, s.stars_3,
                   s.stars_4, s.stars_5
            FROM movies m
            JOIN movie_rating_stats s
                ON m.id = s.movie_id
            WHERE m.id = %s
        """, (movie_id,)).fetchone()

        if not movie:
            abort(404)

        tags = conn.execute("""
            SELECT t.name
            FROM tags t
            JOIN movie_tags mt ON t.id = mt.tag_id
            WHERE mt.movie_id = %s
        """, (movie_id,)).fetchall()

        reviews = conn.execute("""
            SELECT r.*, u.nickname, l.like_count
            FROM reviews r
            JOIN users u ON u.id = r.user_id
            JOIN review_like_stats l ON l.review_id = r.id
            WHERE r.movie_id = %s
            ORDER BY r.updated_at DESC
        """, (movie_id,)).fetchall()

    my_rating = None
    my_review = None
    my_status = None
    liked_ids = set()

    if session.get("user_id"):
        uid = session["user_id"]
        with get_db_connection() as conn:
            my_rating = conn.execute(
                "SELECT rating FROM ratings "
                "WHERE user_id=%s AND movie_id=%s",
                (uid, movie_id)
            ).fetchone()

            my_review = conn.execute(
                "SELECT content FROM reviews "
                "WHERE user_id=%s AND movie_id=%s",
                (uid, movie_id)
            ).fetchone()

            my_status = conn.execute(
                "SELECT status FROM watch_status "
                "WHERE user_id=%s AND movie_id=%s",
                (uid, movie_id)
            ).fetchone()

            liked_ids = {
                r["review_id"] for r in conn.execute(
                    "SELECT review_id FROM review_likes "
                    "WHERE user_id=%s", (uid,)
                ).fetchall()
            }

    return render_template(
        "movie.html",
        my_rating=my_rating,
        my_review=my_review,
        my_status=my_status,
        liked_ids=liked_ids,
        movie=movie, tags=tags, reviews=reviews
    )


@app.route("/ranking")
def ranking():
    with get_db_connection() as conn:
        movies = conn.execute("""
            SELECT m.*, s.average_rating, s.rating_count
            FROM movies m
            JOIN movie_rating_stats s
                ON m.id = s.movie_id
            ORDER BY s.average_rating DESC,
                     s.rating_count DESC, m.id
        """).fetchall()

    return render_template("ranking.html", movies=movies)



@app.context_processor
def csrf_context():
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_hex(32)
    return {"csrf_token": session["_csrf"]}


@app.before_request
def csrf_protect():
    if request.method == "POST":
        expected = session.get("_csrf", "")
        received = request.form.get("_csrf", "")
        if not expected or not hmac.compare_digest(
            expected, received
        ):
            abort(400, "Invalid CSRF token")


from community import register_community
register_community(app, login_required)


from analytics import register_analytics
register_analytics(app)

if __name__ == "__main__":

    app.run(host="127.0.0.1", port=5000, debug=False)
