import json
import re
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "movies.json"

HEADERS = {
    "User-Agent": "NewDouban-CourseProject/1.0"
}

session = requests.Session()
session.headers.update(HEADERS)


def fetch(url):
    response = session.get(url, timeout=20)
    response.raise_for_status()
    return BeautifulSoup(response.text, "html.parser")


def text(node):
    return node.get_text(" ", strip=True) if node else ""


def main():
    soup = fetch("https://movie.douban.com/top250")
    items = soup.select("div.item")[:10]

    if not items:
        raise RuntimeError("未获取到电影列表，请检查网站访问状态")

    movies = []

    for item in items:
        link = item.select_one(".hd a")
        if not link:
            continue

        url = link["href"]
        match = re.search(r"/subject/(\d+)", url)

        if not match:
            continue

        source_id = match.group(1)

        movie = {
            "source_id": source_id,
            "source_url": url,
            "title": text(item.select_one(".title")),
            "release_year": None,
            "director": "",
            "summary": "",
            "source_rating": None,
            "source_rating_count": 0,
            "tags": [],
            "reviews": []
        }

        try:
            time.sleep(3)
            detail = fetch(url)

            year = text(detail.select_one(".year"))
            year_match = re.search(r"\d{4}", year)

            if year_match:
                movie["release_year"] = int(year_match.group())

            movie["director"] = " / ".join(
                text(x) for x in
                detail.select('a[rel="v:directedBy"]')
            )

            movie["summary"] = text(
                detail.select_one('[property="v:summary"]')
            )

            movie["tags"] = [
                text(x) for x in
                detail.select('[property="v:genre"]')
            ]

            rating = text(
                detail.select_one('[property="v:average"]')
            )

            if rating:
                movie["source_rating"] = float(rating)

            count = text(
                detail.select_one('[property="v:votes"]')
            ).replace(",", "")

            if count.isdigit():
                movie["source_rating_count"] = int(count)

            for comment in detail.select(".comment-item")[:3]:
                content = text(comment.select_one(".short"))

                if not content:
                    continue

                star = None

                for node in comment.select(".comment-info span"):
                    classes = node.get("class", [])

                    for cls in classes:
                        m = re.fullmatch(r"allstar([1-5])0", cls)
                        if m:
                            star = int(m.group(1))

                movie["reviews"].append({
                    "content": content,
                    "rating": star,
                    "source_url": url
                })

            required = [
                movie["title"],
                movie["release_year"],
                movie["director"],
                movie["summary"],
                movie["tags"],
                movie["source_rating"],
                movie["reviews"]
            ]

            if not all(required):
                print("SKIP: 字段不完整", movie["title"])
                continue

            movies.append(movie)

            print(
                "OK:",
                movie["title"],
                movie["source_rating"],
                "reviews:", len(movie["reviews"])
            )

        except requests.RequestException as e:
            print("STOP:", e)
            break

    if not movies:
        raise RuntimeError("没有成功采集完整电影数据")

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    OUTPUT.write_text(
        json.dumps(movies, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print("TOTAL MOVIES:", len(movies))
    print("SAVED:", OUTPUT)


if __name__ == "__main__":
    main()
