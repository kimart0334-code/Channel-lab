"""블로그 연구소 — 진단기 v0.1

사용법:
    python3 lab/lab.py <블로그ID> [표본수]

사진(블연플·판다랭·블랙키위·D.I.A)에서 뽑은 항목을 모두 담는다.
계산 가능한 것은 계산하고, 로그인·자체 데이터가 필요한 항목은 '미지원'으로 표시한다.
"""
import re, sys, json, time, statistics, subprocess, urllib.parse

UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
      "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")

GRADES = [("최적4", 95), ("최적3", 90), ("최적2", 85), ("최적1", 80),
          ("준최7", 75), ("준최6", 70), ("준최5.5", 65), ("준최5", 60),
          ("준최4", 52), ("준최3", 44), ("준최2", 34), ("준최1", 20), ("일반", 0)]


def fetch(url, timeout="25"):
    r = subprocess.run(["curl", "-s", "-m", timeout, "-A", UA,
                        "-H", "Accept-Language: ko-KR,ko;q=0.9", url],
                       capture_output=True, text=True)
    return r.stdout


def rss_posts(blog_id):
    x = fetch(f"https://rss.blog.naver.com/{blog_id}.xml")
    name = re.search(r"<title><!\[CDATA\[(.*?)\]\]></title>", x, re.S)
    posts = []
    for it in re.findall(r"<item>(.*?)</item>", x, re.S):
        t = re.search(r"<title><!\[CDATA\[(.*?)\]\]></title>", it, re.S)
        d = re.search(r"<pubDate>(.*?)</pubDate>", it, re.S)
        l = re.search(r"<link><!\[CDATA\[(.*?)\]\]></link>", it, re.S)
        if t:
            posts.append({"title": t.group(1).strip(),
                          "date": d.group(1).strip() if d else "",
                          "link": l.group(1).strip() if l else ""})
    return (name.group(1).strip() if name else blog_id), posts


def probe(title, blog_id):
    """노출 상태 · 블록순위 · 경쟁 블로그 수"""
    q = urllib.parse.quote(title)
    html = fetch(f"https://m.search.naver.com/search.naver?query={q}&where=m_blog")
    ids = []
    for m in re.finditer(r"blog\.naver\.com/([A-Za-z0-9_]+)", html):
        i = m.group(1)
        if i not in ids:
            ids.append(i)
    rank = ids.index(blog_id) + 1 if blog_id in ids else None
    return {"status": "정상노출" if rank else "검색 비허용", "block_rank": rank,
            "competitors": len(ids), "top": ids[:3]}


def title_diag(t):
    head = t.split()[0] if t.split() else ""
    return {
        "length": len(t),
        "has_number": bool(re.search(r"\d", t)),
        "has_brand": bool(re.search(r"[A-Za-z]{2,}", t)),
        "is_question": "?" in t,
        "has_quote": '"' in t,
        "head_word": head,
        "spacing_ok": 15 <= len(t) <= 45,
    }


def grade_of(score):
    for g, cut in GRADES:
        if score >= cut:
            return g
    return "일반"


def analyze(blog_id, n=10, gap=1.5):
    name, posts = rss_posts(blog_id)
    rows = []
    for p in posts[:n]:
        r = probe(p["title"], blog_id)
        rows.append({**p, **r, "diag": title_diag(p["title"])})
        time.sleep(gap)

    shown = [r for r in rows if r["block_rank"]]
    ranks = [r["block_rank"] for r in shown]
    exposure = round(len(shown) / len(rows) * 100, 1) if rows else 0
    rank1_ratio = round(sum(1 for r in ranks if r == 1) / len(rows) * 100, 1) if rows else 0
    missing = len(rows) - len(shown)

    # 자체 지수(0~100): 노출률 60% + 1위 비율 25% + 표본수 안정성 15%
    score = round(exposure * 0.6 + rank1_ratio * 0.25 + min(len(rows) / 10, 1) * 15, 1)
    crank = round(exposure * 0.5 + rank1_ratio * 0.3 + (10 - min(missing, 10)) * 2, 1)

    return {
        "blog_id": blog_id,
        "blog_name": name,
        "sampled": len(rows),
        "rss_total": len(posts),
        "auto": {
            "블로그 지수": {"score": score, "grade": grade_of(score)},
            "C-RANK": {"score": round(crank, 2), "out_of": 100},
            "노출 상태": {"정상노출": len(shown), "검색 비허용": missing,
                       "노출률": exposure},
            "상위노출 결과": {"블록 1위": sum(1 for r in ranks if r == 1),
                        "블록 10위 내": sum(1 for r in ranks if r <= 10),
                        "중앙 순위": statistics.median(ranks) if ranks else None},
            "누락 판별": [r["title"] for r in rows if not r["block_rank"]],
            "포스팅 진단": {
                "평균 제목 길이": round(statistics.mean([r["diag"]["length"] for r in rows]), 1),
                "숫자 포함": sum(1 for r in rows if r["diag"]["has_number"]),
                "질문형": sum(1 for r in rows if r["diag"]["is_question"]),
                "길이 적정(15~45자)": sum(1 for r in rows if r["diag"]["spacing_ok"]),
            },
            "지수 분포": {
                "정상노출": len(shown), "검색 비허용": missing,
                "비율": f"{exposure}%",
            },
        },
        "unsupported": [
            "트래픽 진단 — 네이버 로그인 필요",
            "평균 방문자 — 네이버 로그인 필요",
            "이웃수 — 로그인 필요(공개 위젯 미노출)",
            "블덱스 주제·전체 순위 — 판다랭 자체 데이터",
            "D.I.A / D.I.A+ — 별도 서비스 자체 산식",
            "광고입찰가 — 네이버 검색광고 API 키 필요",
            "인기글 대량추출 — 로그인 필요",
            "AI브리핑 인용 — 네이버 AI 브리핑 결과 수집 필요",
            "틈새키워드 · 키워드 검색량 — 블랙키위/광고 API 필요(문서수는 조회 가능)",
        ],
        "rows": [{k: r[k] for k in ("title", "date", "status", "block_rank", "competitors")}
                 for r in rows],
    }


if __name__ == "__main__":
    bid = sys.argv[1]
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 10
    print(json.dumps(analyze(bid, n), ensure_ascii=False, indent=2))
