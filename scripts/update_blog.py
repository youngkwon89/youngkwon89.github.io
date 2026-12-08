"""네이버 블로그 RSS에서 최신 글을 가져와 index.html의 BLOG 영역을 다시 씁니다."""
import html, re, sys, urllib.request, xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

RSS = "https://rss.blog.naver.com/bmw_lets_go_kim.xml"
PAGE = "index.html"
MAX = 6

def clean(t, n=None):
    t = re.sub(r"<[^>]+>", " ", t or "")
    t = html.unescape(re.sub(r"\s+", " ", t)).strip()
    if n and len(t) > n:
        t = t[:n].rstrip() + "…"
    return t

def main():
    req = urllib.request.Request(RSS, headers={"User-Agent": "Mozilla/5.0 (blog-sync)"})
    data = urllib.request.urlopen(req, timeout=30).read()
    items = ET.fromstring(data).findall("./channel/item")
    import json, os
    try:
        imgs = json.load(open("thumbs/index.json"))
    except Exception:
        imgs = {}
    cards = []
    for it in items[:MAX]:
        title = clean(it.findtext("title"))
        link = (it.findtext("link") or "").strip().split("?")[0]
        cat = clean(it.findtext("category"))
        desc = clean(it.findtext("description"), 90)
        try:
            d = parsedate_to_datetime(it.findtext("pubDate")).strftime("%Y.%m.%d")
        except Exception:
            d = ""
        if not title or not link.startswith("https://"):
            continue
        e = html.escape
        no = link.rstrip("/").rsplit("/", 1)[-1]
        img = imgs.get(no, "")
        pic = f'<img src="{e(img)}" alt="{e(title)}" loading="lazy" width="640" height="400">' if img else ""
        cards.append(
            f'<a class="post" href="{e(link)}" rel="noopener">{pic}<span class="tx"><span class="pc">{e(cat)}</span>'
            f'<b>{e(title)}</b><span class="pd">{e(desc)}</span><time>{e(d)}</time></span></a>'
        )
    if not cards:
        print("no posts parsed; leaving page unchanged")
        return
    page = open(PAGE, encoding="utf-8").read()
    new = re.sub(r"(<!--BLOG:START-->).*?(<!--BLOG:END-->)",
                 lambda m: m.group(1) + "\n" + "\n".join(cards) + "\n" + m.group(2),
                 page, flags=re.S)
    if new != page:
        open(PAGE, "w", encoding="utf-8").write(new)
        print(f"updated {len(cards)} posts")
    else:
        print("no change")

if __name__ == "__main__":
    sys.exit(main())
