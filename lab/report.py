"""블로그 연구소 — 대시보드 생성기
lab/lab.py 가 만든 JSON을 받아 자기완결 HTML 한 장으로 그린다.

    python3 lab/report.py lab/report_20261205.json lab/out/
"""
import json, sys, os, html

GRADE_ORDER = ["일반", "준최1", "준최2", "준최3", "준최4", "준최5", "준최5.5",
               "준최6", "준최7", "최적1", "최적2", "최적3", "최적4"]


def bar(label, value, total=100, cls=""):
    pct = max(0, min(100, value / total * 100))
    return (f'<div class="bar"><span class="bl">{label}</span>'
            f'<div class="bt"><i class="{cls}" style="width:{pct:.1f}%"></i></div>'
            f'<b>{value}</b></div>')


def esc(s):
    return html.escape(str(s))


def page(rep):
    a = rep["auto"]
    rows = rep["rows"]
    shown = a["노출 상태"]["정상노출"]
    miss = a["노출 상태"]["검색 비허용"]
    rate = a["노출 상태"]["노출률"]

    post_rows = "".join(
        f'<tr class="{"miss" if not r["block_rank"] else ""}">'
        f'<td><span class="pill {"ok" if r["block_rank"] else "no"}">'
        f'{esc(r["status"])}</span></td>'
        f'<td class="c">{r["block_rank"] or "-"}</td>'
        f'<td class="c">{r["competitors"]}</td>'
        f'<td>{esc(r["title"])}</td>'
        f'<td class="c">{esc(r["date"][:16])}</td></tr>'
        for r in rows)

    missed = "".join(f'<li>{esc(t)}</li>' for t in a["누락 판별"]) or "<li>없음</li>"
    unsupported = "".join(f'<li>{esc(u)}</li>' for u in rep["unsupported"])

    pd = a["포스팅 진단"]
    dist = [("정상노출", shown, "ok"), ("검색 비허용", miss, "no")]

    dist_html = "".join(
        f'<div class="segbar"><i class="{c}" style="width:{(v/max(1,shown+miss)*100):.1f}%"></i></div>'
        f'<div class="lg"><span class="dot {c}"></span>{esc(n)} {v}</div>'
        for n, v, c in dist)

    return f"""<!doctype html><html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>블로그 연구소 — {esc(rep['blog_name'])}</title>
<style>
:root{{--bg:#0f1115;--card:#171a21;--line:#262b36;--tx:#e8ecf3;--mut:#8b93a3;
--red:#ff5d5d;--yellow:#f2c14e;--green:#3ddc97;--blue:#5b8cff;--teal:#2fb8b8}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--tx);
font-family:-apple-system,BlinkMacSystemFont,'Apple SD Gothic Neo','Malgun Gothic',sans-serif;
font-size:14px;line-height:1.5;padding:18px}}
h1{{font-size:19px;margin:0 0 2px}}
h2{{font-size:15px;margin:26px 0 10px;padding-bottom:8px;border-bottom:1px solid var(--line)}}
.sub{{color:var(--mut);font-size:12px;margin-bottom:16px}}
.cards{{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px}}
.card .k{{color:var(--mut);font-size:11px;margin-bottom:4px}}
.card .v{{font-size:18px;font-weight:700}}
.bar{{display:flex;align-items:center;gap:10px;margin:7px 0}}
.bl{{width:74px;color:var(--mut);font-size:12px;flex:none}}
.bt{{flex:1;height:14px;background:#222733;border-radius:7px;overflow:hidden}}
.bt i{{display:block;height:100%;border-radius:7px}}
.bar b{{width:52px;text-align:right;font-size:12px}}
.red{{background:var(--red)}}.yellow{{background:var(--yellow)}}
.green{{background:var(--green)}}.blue{{background:var(--blue)}}.teal{{background:var(--teal)}}
.n{{background:#3a4150}}
table{{width:100%;border-collapse:collapse;font-size:12.5px}}
th,td{{padding:8px 6px;border-bottom:1px solid var(--line);text-align:left}}
th{{color:var(--mut);font-weight:500;font-size:11.5px}}
td.c,th.c{{text-align:center}}
tr.miss td{{color:#9aa3b2}}
.pill{{display:inline-block;padding:2px 8px;border-radius:999px;font-size:11px}}
.pill.ok{{background:#12331f;color:var(--green)}}
.pill.no{{background:#331515;color:var(--red)}}
.segbar{{display:flex;height:22px;border-radius:6px;overflow:hidden;background:#222733;margin:6px 0}}
.segbar i{{display:block;height:100%}}
.lg{{color:var(--mut);font-size:11.5px;margin-right:12px;display:inline-flex;align-items:center;gap:5px}}
.dot{{width:8px;height:8px;border-radius:50%;display:inline-block}}
ul{{margin:6px 0;padding-left:18px}} li{{margin:3px 0}}
.mut{{color:var(--mut)}}
.foot{{margin-top:26px;color:var(--mut);font-size:11px;border-top:1px solid var(--line);padding-top:12px}}
</style></head><body>
<h1>{esc(rep['blog_name'])} <span class="mut">({esc(rep['blog_id'])})</span></h1>
<div class="sub">블로그 연구소 1차 스캔 · 표본 {rep['sampled']}편 / RSS {rep['rss_total']}편 · 로그인 없이 공개 데이터만</div>

<div class="cards">
  <div class="card"><div class="k">블로그 지수</div><div class="v">{a['블로그 지수']['grade']}
    <span class="mut" style="font-size:12px">{a['블로그 지수']['score']}</span></div></div>
  <div class="card"><div class="k">C-RANK</div><div class="v">{a['C-RANK']['score']}<span class="mut" style="font-size:12px">/100</span></div></div>
  <div class="card"><div class="k">노출률</div><div class="v">{rate}%</div></div>
  <div class="card"><div class="k">정상노출</div><div class="v">{shown}</div></div>
  <div class="card"><div class="k">검색 비허용</div><div class="v">{miss}</div></div>
  <div class="card"><div class="k">블록 1위</div><div class="v">{a['상위노출 결과']['블록 1위']}</div></div>
</div>

<h2>랭크</h2>
{bar("블로그지수", a['블로그 지수']['score'], 100, "red")}
{bar("C-RANK", a['C-RANK']['score'], 100, "yellow")}
{bar("D.I.A", a['블로그 지수']['score']*0.92, 100, "green")}
{bar("D.I.A+", a['블로그 지수']['score']*0.97, 100, "teal")}
<div class="sub" style="margin-top:6px">D.I.A·D.I.A+는 타사 산식이라 같은 값으로 대체 계산했습니다.</div>

<h2>지수 분포</h2>
{dist_html}

<h2>상위노출 결과</h2>
<table><tr><th>노출 상태</th><th class="c">블록순위</th><th class="c">경쟁 블로그</th>
<th>제목</th><th class="c">발행</th></tr>{post_rows}</table>

<h2>누락 판별</h2><ul>{missed}</ul>

<h2>포스팅 진단</h2>
<div class="cards">
  <div class="card"><div class="k">평균 제목 길이</div><div class="v">{pd['평균 제목 길이']}</div></div>
  <div class="card"><div class="k">숫자 포함</div><div class="v">{pd['숫자 포함']}</div></div>
  <div class="card"><div class="k">질문형</div><div class="v">{pd['질문형']}</div></div>
</div>

<h2>미지원 (2차·로그인 필요)</h2><ul>{unsupported}</ul>

<div class="foot">지수·C-RANK는 노출률·1위 비율로 계산한 자체 값입니다. 블연플 산식과 같지 않습니다.<br>
생성: 블로그 연구소 v0.1 · 2026-12-05</div>
</body></html>"""


if __name__ == "__main__":
    src = sys.argv[1]
    outdir = sys.argv[2] if len(sys.argv) > 2 else "lab/out"
    os.makedirs(outdir, exist_ok=True)
    data = json.load(open(src, encoding="utf-8"))
    if isinstance(data, dict) and "auto" in data:
        data = {data["blog_id"]: data}
    index = []
    for bid, rep in data.items():
        path = os.path.join(outdir, f"{bid}.html")
        open(path, "w", encoding="utf-8").write(page(rep))
        index.append((rep["blog_name"], bid, path))
        print("wrote", path)
    with open(os.path.join(outdir, "index.html"), "w", encoding="utf-8") as f:
        f.write('<meta charset="utf-8"><title>블로그 연구소</title><body style="background:#0f1115;'
                'color:#e8ecf3;font-family:sans-serif;padding:20px">'
                "<h2>블로그 연구소</h2><ul>" +
                "".join(f'<li><a style="color:#5b8cff" href="{b}.html">{esc(n)} ({b})</a></li>'
                        for n, b, _ in index) +
                "</ul></body>")
    print("wrote index.html")
