import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

source = ROOT / "data" / "movies.json"
target = ROOT / "data" / "movies_clean.json"

movies = json.loads(source.read_text(encoding="utf-8"))

cleaned = []
seen = set()

for movie in movies:

    sid = str(movie["source_id"]).strip()

    if not sid or sid in seen:
        continue

    seen.add(sid)

    for field in ["title", "director", "summary"]:
        movie[field] = " ".join(
            str(movie.get(field) or "").split()
        )

    movie["tags"] = sorted({
        tag.strip()
        for tag in movie.get("tags", [])
        if tag.strip()
    })

    reviews = []
    review_seen = set()

    for review in movie.get("reviews", []):

        content = " ".join(
            review.get("content", "").split()
        )

        if not content or content in review_seen:
            continue

        review_seen.add(content)
        review["content"] = content

        if review.get("rating") not in range(1, 6):
            review["rating"] = None

        reviews.append(review)

    movie["reviews"] = reviews
    cleaned.append(movie)

target.write_text(
    json.dumps(cleaned, ensure_ascii=False, indent=2),
    encoding="utf-8"
)

print("原始电影数量:", len(movies))
print("清洗后电影数量:", len(cleaned))
print("短评数量:", sum(len(m["reviews"]) for m in cleaned))
print("输出文件:", target)
