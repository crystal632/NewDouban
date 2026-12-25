import hashlib
import json
from pathlib import Path

from db import get_db_connection

ROOT = Path(__file__).resolve().parents[1]

movies = json.loads(
    (ROOT / "data" / "movies_clean.json")
    .read_text(encoding="utf-8")
)

with get_db_connection() as conn:

    for movie in movies:

        movie_id = conn.execute("""
            INSERT INTO movies (
                source_id, source_url, title,
                release_year, director, summary,
                source_rating, source_rating_count
            )
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
            ON CONFLICT (source_id)
            DO UPDATE SET
                title = EXCLUDED.title,
                source_url = EXCLUDED.source_url,
                release_year = EXCLUDED.release_year,
                director = EXCLUDED.director,
                summary = EXCLUDED.summary,
                source_rating = EXCLUDED.source_rating,
                source_rating_count = EXCLUDED.source_rating_count
            RETURNING id
        """, (
            movie["source_id"],
            movie["source_url"],
            movie["title"],
            movie["release_year"],
            movie["director"],
            movie["summary"],
            movie["source_rating"],
            movie["source_rating_count"]
        )).fetchone()["id"]

        for tag in movie["tags"]:

            tag_id = conn.execute("""
                INSERT INTO tags (name)
                VALUES (%s)
                ON CONFLICT (name)
                DO UPDATE SET name = EXCLUDED.name
                RETURNING id
            """, (tag,)).fetchone()["id"]

            conn.execute("""
                INSERT INTO movie_tags (movie_id, tag_id)
                VALUES (%s, %s)
                ON CONFLICT DO NOTHING
            """, (movie_id, tag_id))

        for review in movie["reviews"]:

            token = hashlib.sha256(
                (
                    movie["source_id"] +
                    review["content"]
                ).encode()
            ).hexdigest()[:24]

            username = "imported_" + token

            user_id = conn.execute("""
                INSERT INTO users (
                    username, password_hash, nickname
                )
                VALUES (%s, %s, %s)
                ON CONFLICT (username)
                DO UPDATE SET nickname = EXCLUDED.nickname
                RETURNING id
            """, (
                username,
                "!",
                "豆瓣导入短评"
            )).fetchone()["id"]

            conn.execute("""
                INSERT INTO reviews (
                    user_id, movie_id, content, source_url
                )
                VALUES (%s,%s,%s,%s)
                ON CONFLICT (user_id, movie_id)
                DO NOTHING
            """, (
                user_id,
                movie_id,
                review["content"],
                review["source_url"]
            ))

            if review.get("rating") in range(1, 6):

                conn.execute("""
                    INSERT INTO ratings (
                        user_id, movie_id, rating
                    )
                    VALUES (%s,%s,%s)
                    ON CONFLICT (user_id, movie_id)
                    DO NOTHING
                """, (
                    user_id,
                    movie_id,
                    review["rating"]
                ))

        print("IMPORTED:", movie["title"])

    print("=" * 40)

    for table in [
        "movies", "tags", "movie_tags",
        "users", "reviews", "ratings"
    ]:
        count = conn.execute(
            f"SELECT COUNT(*) AS n FROM {table}"
        ).fetchone()["n"]

        print(table, ":", count)

print("IMPORT SUCCESS")
