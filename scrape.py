#!/usr/bin/env python3
from datetime import datetime, timezone
from email.utils import format_datetime
from html import escape
from html.parser import HTMLParser
from urllib.parse import urljoin
import urllib.request
import time

SOURCE = "https://www.zaobao.com.sg/news/world"
OUT = "world.xml"
MAX_NEWS = 15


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


class ArticleParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.meta_description = ""
        self.paragraphs = []
        self.in_p = False
        self.p_text = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)

        if tag == "meta":
            key = (attrs.get("property") or attrs.get("name") or "").lower()
            if key in ("og:description", "description", "twitter:description"):
                value = attrs.get("content", "").strip()
                if value and not self.meta_description:
                    self.meta_description = value

        if tag == "p":
            self.in_p = True
            self.p_text = []

    def handle_data(self, data):
        if self.in_p:
            self.p_text.append(data)

    def handle_endtag(self, tag):
        if tag == "p" and self.in_p:
            text = " ".join("".join(self.p_text).split())
            if len(text) > 30:
                self.paragraphs.append(text)
            self.in_p = False
            self.p_text = []


def fetch(url):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0"}
    )
    with urllib.request.urlopen(req, timeout=25) as response:
        return response.read().decode("utf-8", errors="replace")


def get_summary(url):
    try:
        html = fetch(url)
        parser = ArticleParser()
        parser.feed(html)

        summary = parser.meta_description

        if not summary and parser.paragraphs:
            summary = " ".join(parser.paragraphs[:2])

        summary = " ".join(summary.split())

        if len(summary) > 350:
            summary = summary[:347] + "..."

        return summary

    except Exception as e:
        print(f"简介抓取失败: {url} | {e}")
        return ""


def main():
    html = fetch(SOURCE)

    parser = NewsParser()
    parser.feed(html)

    news = []
    seen = set()

    for href, title in parser.items:
        url = urljoin(SOURCE, href)

        if url not in seen:
            seen.add(url)
            news.append((url, title))

    news = news[:MAX_NEWS]

    now = datetime.now(timezone.utc)

    rss = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<rss version="2.0"><channel>',
        '<title>联合早报国际新闻</title>',
        f'<link>{escape(SOURCE)}</link>',
        '<description>联合早报国际新闻及新闻简介</description>',
        '<language>zh-cn</language>',
        f'<lastBuildDate>{format_datetime(now)}</lastBuildDate>'
    ]

    for url, title in news:
        print(f"正在抓取简介: {title}")
        summary = get_summary(url)

        rss.append(
            '<item>'
            f'<title>{escape(title)}</title>'
            f'<link>{escape(url)}</link>'
            f'<guid>{escape(url)}</guid>'
            f'<description>{escape(summary)}</description>'
            '</item>'
        )

        time.sleep(0.5)

    rss.append('</channel></rss>')

    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(rss))

    print(f"RSS生成成功：{len(news)} 条新闻，含简介字段")


if __name__ == "__main__":
    main()
