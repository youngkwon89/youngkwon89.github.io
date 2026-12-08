"""네이버 블로그의 전체 글 목록을 모아 blog.html을 만듭니다. (GitHub Actions에서 실행)"""
import html, json, os, re, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

BLOG = "bmw_lets_go_kim"
CATS = {"6": "BMW 출고기", "7": "BMW 차량정보", "8": "BMW 컬러북"}
UA = {"User-Agent": "Mozilla/5.0 (blog-sync)", "Referer": f"https://blog.naver.com/{BLOG}"}
SITE = "https://youngkwon89.github.io/"
PAGES = {
    "6": ("bmw-delivery.html", "의정부 전시장에서 새 BMW를 받아 가신 고객님들의 출고 이야기입니다."),
    "7": ("bmw-info.html", "모델 비교, 구매 방법, 보증·서비스 등 BMW를 살 때 알아두면 좋은 정보입니다."),
    "8": ("bmw-colorbook.html", "BMW 차종별 외장·실내 색상을 실제 모습으로 비교해 볼 수 있습니다."),
}

def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read().decode("utf-8", "replace")

def clean(t, n=None):
    t = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t or ""))).strip()
    return t[:n].rstrip() + "…" if n and len(t) > n else t

def list_posts():
    posts, page = {}, 1
    while page <= 30:
        raw = get(f"https://blog.naver.com/PostTitleListAsync.naver?blogId={BLOG}&viewdate=&currentPage={page}&categoryNo=0&parentCategoryNo=&countPerPage=30")
        raw = raw.replace("\\'", "'")
        data = json.loads(raw)
        items = data.get("postList") or []
        if not items:
            break
        for p in items:
            no = str(p.get("logNo", "")).strip()
            if not no.isdigit():
                continue
            posts[no] = {
                "no": no,
                "title": clean(urllib.parse.unquote_plus(p.get("title", ""))),
                "cat": str(p.get("categoryNo", "")),
                "date": clean(urllib.parse.unquote_plus(p.get("addDate", ""))),
                "desc": "",
            }
        total = int(data.get("totalCount") or 0)
        if total and len(posts) >= total:
            break
        page += 1
    return posts

def rss_extra(posts):
    try:
        root = ET.fromstring(get(f"https://rss.blog.naver.com/{BLOG}.xml").encode("utf-8"))
    except Exception as e:
        print("rss failed", e); return
    for it in root.findall("./channel/item"):
        link = (it.findtext("link") or "").split("?")[0]
        no = link.rstrip("/").rsplit("/", 1)[-1]
        p = posts.setdefault(no, {"no": no, "title": clean(it.findtext("title")), "cat": "", "date": "", "desc": ""})
        p["desc"] = clean(it.findtext("description"), 110)
        if not p["cat"]:
            name = clean(it.findtext("category"))
            p["cat"] = next((k for k, v in CATS.items() if v == name), "")
        try:
            p["date"] = parsedate_to_datetime(it.findtext("pubDate")).strftime("%Y. %m. %d.")
        except Exception:
            pass

def main():
    try:
        posts = list_posts()
    except Exception as e:
        print("title list failed", e); posts = {}
    rss_extra(posts)
    if not posts:
        print("nothing fetched; keep old page"); return
    items = sorted(posts.values(), key=lambda p: int(p["no"]), reverse=True)
    e = html.escape
    def card(p):
        d = f'<span class="pd">{e(p["desc"])}</span>' if p["desc"] else ""
        return (f'<a class="post" href="https://blog.naver.com/{BLOG}/{e(p["no"])}" rel="noopener">'
                f'<b>{e(p["title"])}</b>{d}<time>{e(p["date"])}</time></a>')
    tpl = open("scripts/blog_template.html", encoding="utf-8").read()
    for k, name in CATS.items():
        sel = [p for p in items if p["cat"] == k]
        if not sel:
            print(name, "0 posts; skip"); continue
        f, lead = PAGES[k]
        menu = "".join(f'<a href="{PAGES[c][0]}"{" class=on" if c == k else ""}>{e(CATS[c])}</a>' for c in CATS)
        out = (tpl.replace("{{NAME}}", e(name)).replace("{{FILE}}", f).replace("{{LEAD}}", e(lead))
                  .replace("{{MENU}}", menu).replace("{{COUNT}}", str(len(sel)))
                  .replace("{{POSTS}}", "\n".join(card(p) for p in sel)))
        old = open(f, encoding="utf-8").read() if os.path.exists(f) else ""
        if out != old:
            open(f, "w", encoding="utf-8").write(out)
        print(f, len(sel), "posts")

if __name__ == "__main__":
    main()
