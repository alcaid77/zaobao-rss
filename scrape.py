#!/usr/bin/env python3
from datetime import datetime, timezone
from email.utils import format_datetime
from html import escape
from html.parser import HTMLParser
import urllib.request

SOURCE = "https://www.zaobao.com.sg/news/world"
OUT = "world.xml"

class NewsParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.items = []
        self.current = None

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            href = dict(attrs).get("href", "")
            if href.startswith("/") and "/news/'" not in href:
                self.current = [href, ""]

    def handle_data(self, data):
        if self.current:
            self.current[1] += data

    def handle_endtag(self, tag):
        if tag == "a" and self.current:
            href, title = self.current
            title = " ".join(title.split())
            if "/news/" in href and len(title) > 8:
                self.items.append((href, title))
            self.current = None

def main():
    req = urllib.request.Request(
        SOURCE,
        headers={"User-Agent": "Mozilla/5.0"}
    )

    with urllib.request.urlopen(req, timeout=30) as response:
        html = response.read().decode("utf-8", errors="replace")

    parser = NewsParser()
    parser.feed(html)

    news = []
    seen = set()

    for href, title in parser.items:
        url = "https://www.zaobao.com.sg" + href
        if url not in seen:
            seen.add(url)
            news.append((url, title))

    now = datetime.now(timezone.utc)
    rss = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<rss version="2.0"><channel>',
        '<title>联合早报国际新闻</title>',
        f'<link>{SOURCE}</link>',
        '<description>联合早报国际新闻更新</description>',
        '<language>zh-cn</language>',
        f'<lastBuildDate>{format_datetime(now)}</lastBuildDate>'
    ]

    for url, title in news[:40]:
        rss.append(
            '<item>'
            f'<title>{escape(title)}</title>'
            f'<link>{escape(url)}</link>'
            f'<guid>{escape(url)}</guid>'
            '</item>'
        )

    rss.append('</channel></rss>')

    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(rss))

    print(f"生成完成：{len(news[:40])} 条新闻")

if __name__ == "__main__":
    main()
