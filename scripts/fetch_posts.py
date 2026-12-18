#!/usr/bin/env python3
"""네이버 블로그 RSS를 읽어 posts.json(홈페이지 글 목록)을 만듭니다.

- GitHub Actions가 몇 시간마다 이 스크립트를 실행합니다.
- RSS를 못 읽거나 글이 0개면 기존 posts.json을 그대로 둡니다(사이트가 비지 않도록).
- 테스트할 때는 파일 경로를 넘길 수 있습니다: python3 scripts/fetch_posts.py sample.xml
"""
import html
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path

BLOG_ID = "suniiiovo"
RSS_URL = f"https://rss.blog.naver.com/{BLOG_ID}.xml"
OUT = Path(__file__).resolve().parent.parent / "posts.json"
MAX_POSTS = 10      # 저장할 글 수
SUMMARY_LEN = 90    # 요약 글자 수


def fetch(src: str) -> bytes:
    if src.startswith("http"):
        req = urllib.request.Request(
            src, headers={"User-Agent": "Mozilla/5.0 (compatible; homepage-blog-list)"}
        )
        with urllib.request.urlopen(req, timeout=30) as res:
            return res.read()
    return Path(src).read_bytes()


def clean_text(raw) -> str:
    text = re.sub(r"<[^>]+>", " ", raw or "")
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def shorten(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    cut = text[:limit]
    space = cut.rfind(" ")
    if space > limit * 0.6:
        cut = cut[:space]
    return cut.rstrip(" ,.") + "…"


def clean_link(link) -> str:
    # 네이버 RSS 링크 뒤의 추적용 ?fromRss=... 부분을 뗍니다
    return (link or "").strip().split("?")[0]


def parse(xml_bytes: bytes) -> list:
    root = ET.fromstring(xml_bytes)
    posts = []
    for item in root.iter("item"):
        title = clean_text(item.findtext("title"))
        link = clean_link(item.findtext("link") or item.findtext("guid"))
        if not title or not link:
            continue
        try:
            date = parsedate_to_datetime(item.findtext("pubDate")).date().isoformat()
        except Exception:
            date = ""
        posts.append({
            "title": title,
            "link": link,
            "date": date,
            "category": clean_text(item.findtext("category")),
            "summary": shorten(clean_text(item.findtext("description")), SUMMARY_LEN),
        })
        if len(posts) >= MAX_POSTS:
            break
    return posts


def main() -> int:
    src = sys.argv[1] if len(sys.argv) > 1 else RSS_URL
    try:
        posts = parse(fetch(src))
    except Exception as err:
        print(f"::warning::블로그 RSS를 읽지 못해 기존 글 목록을 유지합니다: {err}")
        return 0
    if not posts:
        print("::warning::RSS에서 글을 찾지 못해 기존 글 목록을 유지합니다.")
        return 0
    data = {"blog": f"https://blog.naver.com/{BLOG_ID}", "posts": posts}
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"블로그 글 {len(posts)}개를 posts.json에 저장했습니다.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
