"""블로그 연구소 — 네이버 블로그 통계(2차 정밀) 수집기

네이버는 블로그 통계 공식 오픈API를 제공하지 않는다.
통계 화면(blog.stat.naver.com)이 내부적으로 부르는 JSON 주소를 로그인 세션으로 호출해야 한다.
따라서 이 모듈은 '로그인 세션이 있을 때'만 동작한다.

확인된 내부 주소 계열(2026-12-05 확인):
  /api/blog/rank/cvContentPc?timeDimention=DATE&startDate=YYYY-MM-DD   조회수 순위
  /api/blog/... (일간현황 / 유입경로 / 사용자분석)

화면 항목(사용자 스크린샷 기준):
  일간현황: 오늘 조회수, 공감수, 댓글수, 이웃증감수,
            조회수 / 방문횟수 / 조회수 순위 / 유입경로 / 성별·연령
  주간·월간 분석: 조회수, 순방문자수, 방문횟수, 평균방문횟수, 재방문율, 이웃증감수

사용법(로그인 세션이 이 브라우저에 있을 때):
    python3 lab/naver_stat.py --cookie "<쿠키 문자열>" --date 2026-12-05
세션 쿠키는 절대 파일에 저장하지 않는다.
"""
import json, sys, urllib.request, urllib.parse

BASE = "https://blog.stat.naver.com"


def _get(path, cookie, params=None):
    url = BASE + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={
        "Cookie": cookie,
        "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
                      "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 "
                      "Mobile/15E148 Safari/604.1",
        "Referer": BASE + "/m/blog/daily/visit",
        "Accept": "application/json",
    })
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read().decode("utf-8"))


def cv_rank(cookie, date):
    """조회수 순위 — 글별 조회수/순위/제목/주소"""
    j = _get("/api/blog/rank/cvContentPc", cookie,
             {"timeDimention": "DATE", "startDate": date})
    rows = j["result"]["statDataList"][0]["data"]["rows"]
    return [dict(zip(rows.keys(), vals)) for vals in zip(*rows.values())]


# 통계 화면 항목 정의 — 2차 정밀에서 채울 자리
FIELDS = {
    "일간현황": ["조회수", "공감수", "댓글수", "이웃증감수", "방문횟수"],
    "주간/월간": ["조회수", "순방문자수", "방문횟수", "평균방문횟수", "재방문율", "이웃증감수"],
    "유입경로": ["검색 유입 키워드", "유입 매체(블로그/카페/인플루언서 등)"],
}


if __name__ == "__main__":
    args = dict(zip(sys.argv[1::2], sys.argv[2::2]))
    cookie = args.get("--cookie")
    date = args.get("--date")
    if not cookie or not date:
        print("need --cookie and --date")
        sys.exit(1)
    print(json.dumps(cv_rank(cookie, date), ensure_ascii=False, indent=1))
