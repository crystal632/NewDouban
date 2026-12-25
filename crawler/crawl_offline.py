import json
import re
from pathlib import Path
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUTPUT = ROOT / "data" / "movies.json"


def text(node):
    return node.get_text(" ", strip=True) if node else ""


def parse_movie(path):
    soup = BeautifulSoup(path.read_bytes(), "html.parser")

    source_id = path.stem
    url = f"https://movie.douban.com/subject/{source_id}/"

    title = text(soup.select_one('[property="v:itemreviewed"]'))

    year_text = text(soup.select_one(".year"))
    year_match = re.search(r"\d{4}", year_text)

    director = " / ".join(
        text(x)
        for x in soup.select('a[rel="v:directedBy"]')
    )

    summary = text(
        soup.select_one('[property="v:summary"]')
    )

    tags = [
        text(x)
        for x in soup.select('[property="v:genre"]')
    ]

    rating_text = text(
        soup.select_one('[property="v:average"]')
    )

    count_text = text(
        soup.select_one('[property="v:votes"]')
    ).replace(",", "")

    reviews = []

    for comment in soup.select(".comment-item"):
        content = text(comment.select_one(".short"))

        if not content:
            continue

        star = None

        for node in comment.select(".comment-info span"):
            for cls in node.get("class", []):
                match = re.fullmatch(r"allstar([1-5])0", cls)

                if match:
                    star = int(match.group(1))

        reviews.append({
            "content": content,
            "rating": star,
            "source_url": url
        })

        if len(reviews) >= 5:
            break

    movie = {
        "source_id": source_id,
        "source_url": url,
        "title": title,
        "release_year": int(year_match.group()) if year_match else None,
        "director": director,
        "summary": summary,
        "source_rating": float(rating_text) if rating_text else None,
        "source_rating_count": int(count_text) if count_text.isdigit() else 0,
        "tags": tags,
        "reviews": reviews
    }

    return movie


movies = []

for path in sorted(RAW.glob("*.html")):

    print("=" * 50)
    print("FILE:", path.name)

    try:
        movie = parse_movie(path)

        print("TITLE:", movie["title"])
        print("YEAR:", movie["release_year"])
        print("DIRECTOR:", movie["director"])
        print("RATING:", movie["source_rating"])
        print("TAGS:", movie["tags"])
        print("SUMMARY LENGTH:", len(movie["summary"]))
        print("REVIEWS:", len(movie["reviews"]))

        if not movie["title"]:
            print("SKIP: 未识别到电影标题")
            continue

        missing = [
            key for key in [
                "release_year", "director", "summary",
                "source_rating", "tags", "reviews"
            ]
            if not movie[key]
        ]

        if missing:
            print("WARNING: 缺失字段:", missing)

        movies.append(movie)

    except Exception as e:
        print("ERROR:", path.name, str(e))

if not movies:
    raise RuntimeError("没有成功解析任何电影")

OUTPUT.write_text(
    json.dumps(movies, ensure_ascii=False, indent=2),
    encoding="utf-8"
)

print("=" * 50)
print("TOTAL MOVIES:", len(movies))
print("TOTAL REVIEWS:", sum(len(m["reviews"]) for m in movies))
print("SAVED:", OUTPUT)
