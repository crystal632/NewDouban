from pathlib import Path
from bs4 import BeautifulSoup
import requests
import time

root = Path(__file__).resolve().parents[1]
output = root / "static/posters"
output.mkdir(exist_ok=True)

for file in sorted((root / "data/raw").glob("*.html")):
    soup = BeautifulSoup(
        file.read_text(encoding="utf-8"),
        "html.parser"
    )

    image = soup.select_one('meta[property="og:image"]')
    url = image.get("content") if image else None

    if not url:
        image = soup.select_one("#mainpic img")
        url = image.get("src") if image else None

    if not url:
        print("SKIP:", file.stem, "未找到海报")
        continue

    try:
        response = requests.get(url, timeout=20)
        response.raise_for_status()

        if not response.headers.get(
            "Content-Type", ""
        ).startswith("image/"):
            raise ValueError("返回内容不是图片")

        target = output / f"{file.stem}.jpg"
        target.write_bytes(response.content)

        print("SUCCESS:", target.name, len(response.content))
        time.sleep(2)

    except requests.RequestException as e:
        print("STOP:", e)
        break
    except ValueError as e:
        print("SKIP:", e)

print("POSTER DOWNLOAD FINISHED")
