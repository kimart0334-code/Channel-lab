"""왜 노출됐고 왜 안 됐는지 — 글 단위 특징 비교

    python3 lab/why.py kimart0334
"""
import re, sys, html, json, subprocess, statistics
from collections import Counter

UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 "
      "(KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")


def curl(u, timeout=25):
    return subprocess.run(["curl", "-sL", "-m", str(timeout), "-A", UA, u],
                          capture_output=True, text=True).stdout


def rss(blog):
    x = curl(f"https://rss.blog.naver.com/{blog}.xml")
    out = []
    for it in re.findall(r"<item>(.*?)</item>", x, re.S):
        t = re.search(r"<title>\s*(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?\s*</title>", it, re.S)
        l = re.search(r"<link>\s*(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?\s*</link>", it, re.S)
        d = re.search(r"<pubDate>(.*?)</pubDate>", it, re.S)
        if not (t and l):
            continue
        out.append({
            "title": html.unescape(t.group(1)).strip(),
            "link": l.group(1).strip(),
            "date": (d.group(1).strip() if d else ""),
            "logNo": re.search(r"/(\d{6,})", l.group(1)).group(1) if re.search(r"/(\d{6,})", l.group(1)) else "",
        })
    return out


def probe(title, blog):
    q = title.replace('"', " ")
    h = curl("https://m.search.naver.com/search.naver?query=" + __import__("urllib.parse").parse.quote(q) + "&where=m_blog")
    ids = re.findall(r"blog\.naver\.com/([A-Za-z0-9_]+)", h)
    seen, order = set(), []
    for i in ids:
        if i not in seen:
            seen.add(i); order.append(i)
    return (order.index(blog) + 1) if blog in order else None


def body(link):
    u = link.replace("blog.naver.com", "m.blog.naver.com")
    h = curl(u)
    h = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", h, flags=re.S)
    m = re.search(r'class="[^"]*se-main-container[^"]*"(.*?)<div class="se_component_wrap', h, re.S)
    seg = m.group(1) if m else h
    imgs = re.findall(r'<img[^>]+src="([^"]+)"', seg)
    txt = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", seg))).strip()
    heads = len(re.findall(r"se-component se-text", seg))
    return txt, imgs, heads


def features(p):
    txt, imgs, blocks = body(p["link"])
    chars = len(txt.replace(" ", ""))
    title = p["title"]
    # 제목 낱말이 첫 200자에 들어 있는가
    tks = [w for w in re.findall(r"[가-힣]{2,}|[A-Za-z]{2,}", title)][:6]
    head200 = txt[:200]
    title_in_head = sum(1 for w in tks if w in head200) / max(1, len(tks))
    # 최다 반복 단어 밀도
    words = [w for w in re.findall(r"[가-힣]{2,}", txt) if len(w) >= 2]
    c = Counter(words)
    top = c.most_common(1)[0] if c else ("", 0)
    density = top[1] / max(1, len(words)) * 100
    # 숫자·기간 표기(정보성)
    nums = len(re.findall(r"\d", txt))
    return {
        "title": title, "chars": chars, "images": len(imgs), "blocks": blocks,
        "titleLen": len(title), "titleInHead": round(title_in_head, 2),
        "topWord": top[0], "topCount": top[1], "density": round(density, 2),
        "digits": nums, "logNo": p["logNo"],
    }


def main(blog, n=10):
    posts = rss(blog)[:n]
    rows = []
    for p in posts:
        r = probe(p["title"], blog)
        f = features(p)
        f["rank"] = r
        f["date"] = p["date"][:16]
        rows.append(f)
        print(".", end="", flush=True)
    print()

    ok = [r for r in rows if r["rank"]]
    no = [r for r in rows if not r["rank"]]
    top = [r for r in rows if r["rank"] == 1]

    def avg(rs, k):
        return round(statistics.mean([r[k] for r in rs]), 1) if rs else 0

    print(f"\n[{blog}] 표본 {len(rows)}편 · 노출 {len(ok)} · 누락 {len(no)} · 1위 {len(top)}")
    print(f"{'구분':<6}{'편수':>4}{'글자수':>8}{'이미지':>7}{'제목길이':>8}{'제목→첫문단':>10}{'최다어밀도':>9}")
    for name, rs in (("노출", ok), ("1위", top), ("누락", no)):
        if rs:
            print(f"{name:<6}{len(rs):>4}{avg(rs,'chars'):>8}{avg(rs,'images'):>7}"
                  f"{avg(rs,'titleLen'):>8}{avg(rs,'titleInHead'):>10}{avg(rs,'density'):>9}")

    print("\n누락 상세")
    for r in no:
        print(f"  · {r['chars']:>6}자 · 사진{r['images']:>2} · 제목{r['titleLen']:>3}자 · "
              f"제목어 첫문단 {r['titleInHead']} · 최다어 '{r['topWord']}' {r['topCount']}회({r['density']}%)")
        print(f"    {r['title'][:52]}")

    print("\n1위 상세")
    for r in top[:5]:
        print(f"  · {r['chars']:>6}자 · 사진{r['images']:>2} · 제목{r['titleLen']:>3}자 · "
              f"제목어 첫문단 {r['titleInHead']} · 최다어 '{r['topWord']}' {r['topCount']}회({r['density']}%)")
        print(f"    {r['title'][:52]}")

    json.dump(rows, open(f'lab/why_{blog}.json', 'w'), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "kimart0334",
         int(sys.argv[2]) if len(sys.argv) > 2 else 10)
