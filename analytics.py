from flask import render_template, session
from db import get_db_connection


def register_analytics(app):

    @app.get("/analytics")
    def analytics():
        with get_db_connection() as conn:
            totals = conn.execute("""
                SELECT
                    (SELECT COUNT(*) FROM movies) AS movies,
                    (SELECT COUNT(*) FROM tags) AS tags,
                    (SELECT COUNT(*) FROM ratings) AS ratings,
                    (SELECT COUNT(*) FROM reviews) AS reviews,
                    (SELECT COUNT(*) FROM users
                     WHERE password_hash <> '!') AS users,
                    (SELECT COUNT(*) FROM collections) AS collections,
                    (SELECT COUNT(*) FROM follows) AS follows,
                    (SELECT COUNT(*) FROM review_likes) AS likes
            """).fetchone()

            genres = conn.execute("""
                SELECT t.name, COUNT(mt.movie_id) AS count
                FROM tags t
                LEFT JOIN movie_tags mt ON mt.tag_id=t.id
                GROUP BY t.id,t.name
                ORDER BY count DESC,t.name
            """).fetchall()

            ratings = conn.execute("""
                SELECT g.star,COUNT(r.id) AS count
                FROM generate_series(1,5) AS g(star)
                LEFT JOIN ratings r ON r.rating=g.star
                GROUP BY g.star
                ORDER BY g.star DESC
            """).fetchall()

            movies = conn.execute("""
                SELECT *
                FROM movie_rating_stats
                ORDER BY average_rating DESC,rating_count DESC
            """).fetchall()

            years = conn.execute("""
                SELECT release_year,COUNT(*) AS count
                FROM movies
                WHERE release_year IS NOT NULL
                GROUP BY release_year
                ORDER BY release_year
            """).fetchall()

        return render_template(
            "analytics.html",
            totals=totals,
            genres=genres,
            ratings=ratings,
            movies=movies,
            years=years
        )

    @app.get("/recommend")
    def recommend():
        uid = session.get("user_id")

        with get_db_connection() as conn:
            preferences = conn.execute("""
                SELECT t.name,COUNT(*) AS weight
                FROM ratings r
                JOIN movie_tags mt ON mt.movie_id=r.movie_id
                JOIN tags t ON t.id=mt.tag_id
                WHERE r.user_id=%s AND r.rating>=4
                GROUP BY t.id,t.name
                ORDER BY weight DESC,t.name
            """, (uid,)).fetchall()

            movies = conn.execute("""
                WITH preferences AS (
                    SELECT mt.tag_id,COUNT(*) AS weight
                    FROM ratings r
                    JOIN movie_tags mt
                        ON mt.movie_id=r.movie_id
                    WHERE r.user_id=%s AND r.rating>=4
                    GROUP BY mt.tag_id
                ),
                matches AS (
                    SELECT mt.movie_id,
                        SUM(p.weight) AS match_score,
                        STRING_AGG(t.name,'、' ORDER BY t.name)
                            AS matched_tags
                    FROM movie_tags mt
                    JOIN preferences p ON p.tag_id=mt.tag_id
                    JOIN tags t ON t.id=mt.tag_id
                    GROUP BY mt.movie_id
                )
                SELECT m.*,s.average_rating,s.rating_count,
                    COALESCE(a.match_score,0) AS match_score,
                    a.matched_tags
                FROM movies m
                JOIN movie_rating_stats s
                    ON s.movie_id=m.id
                LEFT JOIN matches a ON a.movie_id=m.id
                WHERE NOT EXISTS (
                    SELECT 1 FROM watch_status w
                    WHERE w.movie_id=m.id
                    AND w.user_id=%s
                    AND w.status='watched'
                )
                AND NOT EXISTS (
                    SELECT 1 FROM ratings r
                    WHERE r.movie_id=m.id AND r.user_id=%s
                )
                ORDER BY match_score DESC,
                    s.average_rating DESC,
                    s.rating_count DESC,m.id
                LIMIT 12
            """, (uid,uid,uid)).fetchall()

        return render_template(
            "recommend.html",
            movies=movies,
            preferences=preferences
        )
