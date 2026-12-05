"""블로그 연구소 — 주제 집중도 / 잡블로그 판정
제목을 토큰으로 쪼개 블로그의 주제 축을 만들고, 축에서 벗어난 글을 골라낸다.

    python3 lab/topic.py lab/report_20261205.json
"""
import json, re, sys
from collections import Counter

STOP = set("""있어요 합니다 합니다 하세요 보세요 드세요 주세요 이에요 예요 거예요
그리고 그런데 하지만 이것 저것 우리 여러 지금 오늘 이번 내일 어제 정말 너무 아주 매우
때문 이유 경우 정도 부분 생각 사람 하나 둘 것 수 등 및 더 잘 안 못 다 또 그 저 이
합니다입니다 습니다 네요 죠 지요 까요 나요 어요 아요""".split())

TOKEN = re.compile(r"[가-힣]{2,}|[A-Za-z]{2,}|\d{2,}")


def tokens(title):
    out = []
    for t in TOKEN.findall(title):
        t = t.strip()
        if t in STOP or len(t) < 2:
            continue
        # 흔한 어미 꼬리 제거
        for suf in ("입니다", "합니다", "해요", "예요", "이에요", "하는", "부터", "까지", "에서"):
            if t.endswith(suf) and len(t) > len(suf) + 1:
                t = t[: -len(suf)]
        if len(t) >= 2 and t not in STOP:
            out.append(t)
    return out


def analyze(posts, top_n=12):
    docs = [(p["title"], tokens(p["title"])) for p in posts]
    df = Counter()
    for _, ts in docs:
        for t in set(ts):
            df[t] += 1

    # 블로그 주제 축 = 여러 글에 반복 등장하는 토큰
    axis = [w for w, c in df.most_common(60) if c >= 2][:top_n]
    axis_set = set(axis)

    rows = []
    for title, ts in docs:
        if not ts:
            score = 0.0
        else:
            score = len([t for t in ts if t in axis_set]) / len(ts)
        rows.append({"title": title, "tokens": ts, "fit": round(score, 2),
                     "off": score == 0})

    off = [r for r in rows if r["off"]]
    concentration = round((len(rows) - len(off)) / len(rows) * 100, 1) if rows else 0

    # 잡블로그 위험도: 이탈률 + 주제 축의 흩어짐(엔트로피 근사)
    total = sum(df[w] for w in axis) or 1
    share = [df[w] / total for w in axis]
    entropy = -sum(s * (s and __import__("math").log(s)) for s in share if s > 0)
    max_ent = __import__("math").log(len(axis)) if len(axis) > 1 else 1
    spread = entropy / max_ent if max_ent else 0

    risk = round((100 - concentration) * 0.7 + spread * 30, 1)

    return {
        "axis": axis,
        "concentration": concentration,
        "off_count": len(off),
        "off_posts": [{"title": r["title"], "tokens": r["tokens"]} for r in off],
        "spread": round(spread, 2),
        "risk": risk,
        "verdict": ("잡블로그 위험 높음" if risk >= 45 else
                    "경계" if risk >= 30 else "주제 집중 양호"),
        "rows": rows,
    }


if __name__ == "__main__":
    data = json.load(open(sys.argv[1], encoding="utf-8"))
    for bid, rep in data.items():
        r = analyze(rep["rows"])
        print(f'\n[{rep["blog_name"]}] 집중도 {r["concentration"]}% · 이탈 {r["off_count"]}편 · '
              f'분산 {r["spread"]} · 위험도 {r["risk"]} → {r["verdict"]}')
        print("  주제축:", ", ".join(r["axis"][:10]))
        for o in r["off_posts"][:6]:
            print("   이탈:", o["title"][:56], "|", ",".join(o["tokens"][:5]))
        rep["topic"] = {k: v for k, v in r.items() if k != "rows"}
    json.dump(data, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
