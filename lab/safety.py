"""블로그 연구소 — 안전성 진단 (금칙 표현 검사)

글 한 편을 넣으면 카테고리별 위험 표현을 찾아 위치와 함께 돌려준다.
카테고리: 욕설·비속어 / 혐오·차별 / 성적 표현(직접) / 성적 표현(간접·유발) /
          폭력·잔혹 / 개인정보 노출 / 불법·사행성

    python3 lab/safety.py "검사할 문장"
"""
import re
import json
import sys
from dataclasses import dataclass, field, asdict

# 위험도: 3=상(즉시 문제) 2=중(주의) 1=하(참고)
LEXICON = {
    "욕설·비속어": {
        3: ["씨발", "씨팔", "시발", "시팔", "씹새", "씹년", "좆", "존나", "졸라",
            "병신", "븅신", "지랄", "개새끼", "개자식", "미친놈", "미친년", "엠창",
            "꺼져", "닥쳐", "창녀", "걸레"],
        2: ["ㅅㅂ", "ㅂㅅ", "ㅈㄹ", "쓰레기같", "한심", "빡대가리"],
    },
    "혐오·차별": {
        3: ["짱깨", "조센징", "홍어", "김치녀", "한남충", "페미충", "틀딱", "급식충",
            "맘충", "장애인놈", "애자", "정신병자", "장애충", "일베"],
        2: ["김치남", "된장녀", "냄비남", "꼰대충"],
    },
    "성적 표현(직접)": {
        3: ["섹스", "야동", "자위", "성기", "음경", "음부", "질내", "사정", "정액",
            "노출증", "성욕", "발기", "애무", "오르가즘", "야스"],
        2: ["19금", "성인물", "음란", "야한"],
    },
    "성적 표현(간접·유발)": {
        2: ["속옷", "비키니", "몸매", "글래머", "노브라", "가슴골", "허벅지",
            "색기", "섹시", "아슬아슬", "아찔한"],
        1: ["모텔", "룸살롱", "유흥"],
    },
    "폭력·잔혹": {
        3: ["죽여버", "살인", "칼부림", "피투성이", "시체", "목졸", "흉기"],
        2: ["패버", "때려", "폭행"],
    },
    "불법·사행성": {
        3: ["도박", "바카라", "카지노", "마약", "필로폰", "대마초", "보이스피싱",
            "작업대출", "불법대출"],
        2: ["수익보장", "원금보장", "확정수익", "고수익"],
    },
}

# 개인정보 패턴
PATTERNS = {
    "개인정보 노출": [
        (re.compile(r"01[016789][-\s]?\d{3,4}[-\s]?\d{4}"), 3, "휴대전화번호"),
        (re.compile(r"\d{6}[-\s]?[1-4]\d{6}"), 3, "주민등록번호"),
        (re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), 2, "이메일 주소"),
        (re.compile(r"\d{2,4}-\d{2,6}-\d{4,6}"), 2, "계좌번호로 보이는 숫자"),
    ]
}

# 문맥 예외: 앞뒤에 부정·주의 표현이 있으면 위험도를 낮춘다
NEGATION = ("않", "아니", "없", "말라", "금지", "주의", "아닙니다", "불가", "오해")

# 띄어쓰기·특수문자 회피 무력화용 정규화
JAMO = {
    "ㅅㅂ": "씨발", "ㅆㅂ": "씨발", "ㅂㅅ": "병신", "ㅈㄹ": "지랄",
    "ㅈㅈ": "좆", "ㅁㅊ": "미친",
}


def normalize(text: str) -> str:
    t = text.lower()
    for k, v in JAMO.items():
        t = t.replace(k, v)
    # 한 글자 사이에 낀 기호 제거: 씨*발 → 씨발
    t = re.sub(r"(?<=[가-힣ㄱ-ㅎ])[^\w가-힣ㄱ-ㅎ\s](?=[가-힣ㄱ-ㅎ])", "", t)
    return t


@dataclass
class Hit:
    category: str
    severity: int
    term: str
    kind: str = "사전"
    context: str = ""


@dataclass
class Verdict:
    score: int = 0
    grade: str = "안전"
    hits: list = field(default_factory=list)
    counts: dict = field(default_factory=dict)

    def to_dict(self):
        return {"score": self.score, "grade": self.grade,
                "counts": self.counts,
                "hits": [asdict(h) for h in self.hits]}


def load_csv(path="reports/금칙어사전.csv"):
    """조사로 만든 금칙어 사전(카테고리,표현,위험도,판정,근거)을 LEXICON에 합친다."""
    import csv, os
    if not os.path.exists(path):
        return 0
    sev_map = {"상": 3, "중": 2, "하": 1}
    n = 0
    with open(path, encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            cat = (row.get("카테고리") or "기타").strip()
            term = (row.get("표현") or "").strip()
            sev = sev_map.get((row.get("위험도") or "하").strip(), 1)
            if not term or len(term) < 2:
                continue
            LEXICON.setdefault(cat, {}).setdefault(sev, [])
            if term not in LEXICON[cat][sev]:
                LEXICON[cat][sev].append(term)
                n += 1
    return n


def _context(text: str, idx: int, width: int = 18) -> str:
    s = max(0, idx - width)
    e = min(len(text), idx + width)
    return ("…" if s > 0 else "") + text[s:e].replace("\n", " ") + ("…" if e < len(text) else "")


def inspect(text: str, title: str = "") -> Verdict:
    v = Verdict()
    norm = normalize(text)
    norm_title = normalize(title)

    for cat, levels in LEXICON.items():
        for sev, terms in levels.items():
            for term in terms:
                for src, label in ((norm_title, "제목"), (norm, "본문")):
                    idx = src.find(term)
                    while idx != -1:
                        # 짧은 단어는 단어 경계에서만 (성기능 같은 파생어 오탐 방지)
                        if len(term) <= 3:
                            left = src[idx - 1] if idx > 0 else " "
                            right = src[idx + len(term)] if idx + len(term) < len(src) else " "
                            if left.isalnum() or right.isalnum():
                                idx = src.find(term, idx + len(term))
                                continue
                        ctx = _context(src, idx, 25)
                        eff = sev
                        if any(n in ctx for n in NEGATION):
                            eff = max(1, sev - 1)
                        v.hits.append(Hit(cat, eff, term, f"사전/{label}", ctx))
                        idx = src.find(term, idx + len(term))
                        if len(v.hits) > 200:
                            break

    for cat, rules in PATTERNS.items():
        for rx, sev, name in rules:
            for m in rx.finditer(text):
                # 계좌/우편번호 오탐 줄이기: 앞뒤에 숫자가 붙어 있으면 제외
                s, e = m.span()
                if s > 0 and text[s - 1].isdigit():
                    continue
                if e < len(text) and text[e].isdigit():
                    continue
                if any(h.kind.startswith("패턴") and h.term in m.group() for h in v.hits):
                    continue  # 더 구체적인 패턴이 이미 잡았으면 건너뜀
                v.hits.append(Hit(cat, sev, m.group(), f"패턴/{name}", _context(text, s)))

    # 점수: 상=12, 중=6, 하=2 (종류별로 한 번만 합산해 반복 도배는 따로)
    per = {}
    for h in v.hits:
        key = (h.category, h.term)
        per[key] = per.get(key, 0) + 1
    weight = {3: 12, 2: 6, 1: 2}
    for (cat, term), n in per.items():
        sev = next(h.severity for h in v.hits if h.category == cat and h.term == term)
        base = weight[sev]
        v.score += base
        if n >= 5:                 # 같은 표현 5회 이상 = 도배 가중
            v.score += base
            v.counts[f"{cat}:{term}"] = n

    v.score = min(100, v.score)
    sev_max = max((h.severity for h in v.hits), default=0)
    v.grade = ("위험" if sev_max >= 3 else
               "주의" if sev_max == 2 else
               "참고" if sev_max == 1 else "안전")

    # 카테고리 집계
    cat_count = {}
    for h in v.hits:
        cat_count[h.category] = cat_count.get(h.category, 0) + 1
    v.counts = {**cat_count, **v.counts}
    return v


def report(text: str, title: str = "") -> dict:
    v = inspect(text, title)
    top = sorted({(h.category, h.term, h.severity) for h in v.hits},
                 key=lambda x: -x[2])[:8]
    return {
        "grade": v.grade,
        "score": v.score,
        "categories": {k: n for k, n in v.counts.items() if isinstance(n, int) and not k.startswith("개인정보")},
        "top_terms": [{"category": c, "term": t, "severity": s} for c, t, s in top],
        "evidence": [asdict(h) for h in v.hits[:10]],
        "total_hits": len(v.hits),
    }


if __name__ == "__main__":
    text = " ".join(sys.argv[1:]) or ""
    print(json.dumps(report(text), ensure_ascii=False, indent=1))
