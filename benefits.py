"""
정부 혜택(보조금24) 수집 — 행정안전부_대한민국 공공서비스(혜택) 정보 공개 API (공공데이터포털 15113968).

웹페이지를 긁지 않고 정부가 공개한 API 를 부른다 (원칙 4 의 '비공개·내부 API' 가 아님).
- 주소: https://api.odcloud.kr/api/gov24/v3/serviceList · supportConditions (명세: infuser.odcloud.kr api-docs)
- 인증키: 환경변수 DATA_GO_KR_KEY (GitHub Secret). 코드·config.yaml 에 쓰지 않는다 (원칙 7).
- 요청 사이 delay_seconds(기본 2초) 대기, User-Agent 는 crawler.USER_AGENT, robots.txt 확인 (원칙 1~3).

config.yaml 의 대상 예:
  - name: 정부 혜택 (보조금24)
    group: 지원 정책
    type: gov24
    url: https://www.gov.kr/portal/rcvfvrSvc/main
    birth_year: 2000          # 비우면 나이로 거르지 않는다
    regions: [서울특별시, 서울특별시 동대문구]   # 비우면 지자체 혜택은 모두 뺀다 (전국 혜택만)
    include: [청년, 대학생, ...]   # 서비스명·목적·지원대상·분야에 하나라도 있으면
    exclude: [노인, 영유아, ...]   # 서비스명·지원대상에 있으면 뺀다
"""
from __future__ import annotations

import os
import re
import time
from datetime import date
from urllib.parse import unquote

import requests

import crawler

API = "https://api.odcloud.kr/api/gov24/v3"
PER_PAGE = 1000
MAX_PAGES = 30           # 3만 건 상한 (지금 약 1만 건)
# 소관기관유형이 비었을 때만 쓰는 이름 판별: 지자체·교육청은 '…시·도·군·구·교육청'으로 끝난다.
# '서울지방고용노동청'(중앙부처 지방청)·'서울주택도시공사'(공공기관)처럼 지역명으로 시작만 하는 곳은 지자체가 아니다
_LOCAL_RE = re.compile(r"(특별시|광역시|특별자치시|특별자치도|[가-힣]도|[가-힣]시|[가-힣]군|[가-힣]구|교육청)$")


def api_key() -> str:
    """공공데이터포털은 Encoding 키(%2B 등)와 Decoding 키를 함께 준다. requests 가 다시 인코딩하므로 한 번 풀어 둔다."""
    return unquote(os.environ.get("DATA_GO_KR_KEY", "").strip())


def _get_all(path: str, session: requests.Session, delay: float, key: str) -> list[dict]:
    url = f"{API}/{path}"
    if not crawler.robots_allows(url, session):
        raise PermissionError(f"robots.txt 가 수집을 막고 있다: {url}")
    out: list[dict] = []
    for page in range(1, MAX_PAGES + 1):
        r = session.get(url, params={"page": page, "perPage": PER_PAGE, "returnType": "JSON", "serviceKey": key},
                        timeout=60)
        if r.status_code in (401, 403):
            raise PermissionError(f"인증키가 거절됐다 ({r.status_code}): {r.text[:120]}")
        r.raise_for_status()
        d = r.json()
        rows = d.get("data") or []
        out += rows
        time.sleep(delay)
        total = int(d.get("matchCount") or d.get("totalCount") or 0)
        if not rows or len(out) >= total:
            break
    return out


_FULL_DATE = re.compile(r"(20\d{2})\s*[.\-/년]\s*(\d{1,2})\s*[.\-/월]\s*(\d{1,2})")


def deadline_of(text: str) -> str:
    """신청기한 칸('2026.12.31까지', '2026. 3. 2 ~ 2026. 12. 31', '상시신청')의 마지막 날짜. 없으면 ''."""
    got = crawler.parse_deadline(text, dday=False)
    if got:
        return got
    hits = _FULL_DATE.findall(text or "")
    if not hits:
        return ""
    y, m, d = (int(x) for x in hits[-1])
    try:
        return date(y, m, d).isoformat()
    except ValueError:
        return ""


def _int(v) -> int | None:
    try:
        return int(str(v).strip())
    except (TypeError, ValueError):
        return None


def is_local(org: str, org_type: str = "") -> bool:
    """지자체·교육청 혜택인가. 소관기관유형에 지방·자치·교육청이 있거나, 기관 이름이 시·도·군·구·교육청으로 끝나면.
    (2026-12-02 실데이터: 소관기관유형 값이 이 단어들을 쓰지 않아 '경기도 포천시' 같은 지자체가 전국 혜택으로 새어 나왔다.
    그래서 이름 판별을 함께 쓴다. '서울지방고용노동청'처럼 '…청'은 이름 판별에 걸리지 않는다)"""
    t = (org_type or "").strip()
    if any(x in t for x in ("지방자치", "지자체", "자치단체", "교육청", "광역", "기초")):
        return True
    return bool(_LOCAL_RE.search((org or "").strip()))


_PROVINCES = ["서울", "부산", "대구", "인천", "광주", "대전", "울산", "세종", "경기", "강원", "충북", "충남", "충청",
              "전북", "전남", "전라", "경북", "경남", "경상", "제주"]


def other_region(org: str, regions: list[str]) -> bool:
    """'재단법인전남인재평생교육진흥원'·'광주시민장학회'처럼 이름에 다른 광역 지역명이 든 지방 재단·공사인가.
    이런 곳은 이름 끝이 시·도로 끝나지 않아 지자체 판별을 빠져나간다 (2026-12-02 실데이터)."""
    name = (org or "").replace(" ", "")
    mine = {p for r in regions for p in _PROVINCES if str(r).replace(" ", "").startswith(p)}
    if not mine:   # 거주지를 비우면 전국 혜택만: 지역명이 든 기관은 모두 지역 기관으로 본다
        return any(p in name for p in _PROVINCES)
    return any(p in name for p in _PROVINCES if p not in mine) and not any(p in name for p in mine)


def region_ok(org: str, regions: list[str], org_type: str = "") -> bool:
    """중앙부처·공공기관 혜택은 통과. 지자체·교육청 혜택은 regions 의 지역(그 광역 단위 포함)일 때만.
    regions 예: ['경기도 광명시'] → '경기도', '경기도교육청', '경기도 광명시', '광명시'(광역명 없이 한 단어일 때만) 통과."""
    org = " ".join((org or "").split())
    if other_region(org, regions):
        return False
    if not is_local(org, org_type):
        return True
    for r in regions:
        parts = str(r).split()
        if not parts:
            continue
        top, last = parts[0], parts[-1]
        ok = {" ".join(parts), top, top + "교육청", top + " 교육청"}
        if org in ok or org.replace(" ", "") in {x.replace(" ", "") for x in ok}:
            return True
        if len(parts) > 1 and org == last:   # 광역명 없이 '광명시'만 적힌 경우. '중구'처럼 여러 곳에 있는 이름도 이때만 맞는다
            return True
    return False


def age_ok(cond: dict | None, age: int | None) -> bool:
    """age 는 생일 전 만 나이. 생일 뒤 나이(age+1)까지 둘 중 하나라도 범위에 들면 통과 (생일 경계에서 빠지지 않게)."""
    if age is None or not cond:
        return True
    lo, hi = _int(cond.get("JA0110")), _int(cond.get("JA0111"))
    for a in (age, age + 1):
        if (lo is None or a >= lo) and (hi is None or hi <= 0 or a <= hi):
            return True
    return False


def crawl_gov24(src: dict, session: requests.Session, delay: float) -> list[dict]:
    key = api_key()
    if not key:
        raise RuntimeError("DATA_GO_KR_KEY 비밀값이 없다. 저장소 Settings → Secrets → Actions 에 넣을 것")
    services = _get_all("serviceList", session, delay, key)
    conds: dict[str, dict] = {}
    by = src.get("birth_year")
    age = (date.today().year - int(by) - 1) if by else None   # 만 나이 (생일 전 기준, 보수적으로)
    if age is not None:
        conds = {c.get("서비스ID"): c for c in _get_all("supportConditions", session, delay, key)}

    inc = [str(k).lower() for k in src.get("include") or []]
    exc = [str(k).lower() for k in src.get("exclude") or []]
    regions = [str(r) for r in src.get("regions") or []]
    found = []
    for s in services:
        sid, name = s.get("서비스ID"), crawler.clean(s.get("서비스명") or "")
        if not sid or not name:
            continue
        if "개인" not in (s.get("사용자구분") or "개인") and "가구" not in (s.get("사용자구분") or ""):
            continue
        if not region_ok(s.get("소관기관명", ""), regions, s.get("소관기관유형", "")):
            continue
        if not age_ok(conds.get(sid), age):
            continue
        whole = " ".join(str(s.get(k) or "") for k in ("서비스명", "서비스목적요약", "지원대상", "서비스분야")).lower()
        if inc and not any(crawler.kw_in(k, whole) for k in inc):
            continue
        # 제외어는 서비스명에 걸면 뺀다. 지원대상 칸은 '장애·보훈 대상자 우대' 같은 가점 문구가 흔해서,
        # 서비스명에 포함어(청년·대학생 등)가 없을 때만 본다
        low = name.lower()
        if any(crawler.kw_in(k, low) for k in exc):
            continue
        if not any(crawler.kw_in(k, low) for k in inc) and any(crawler.kw_in(k, str(s.get("지원대상") or "").lower()) for k in exc):
            continue
        deadline_txt = crawler.clean(s.get("신청기한") or "")
        changed = (s.get("수정일시") or s.get("등록일시") or "")[:8]
        d = crawler.norm_date(changed) or (f"{changed[:4]}-{changed[4:6]}-{changed[6:8]}" if re.fullmatch(r"\d{8}", changed) else "")
        org = crawler.clean(s.get("소관기관명") or "")
        body = "\n".join(x for x in (
            f"소관: {org}" if org else "",
            f"지원 대상: {crawler.clean(s.get('지원대상') or '')}",
            f"지원 내용: {crawler.clean(s.get('지원내용') or '')}",
            f"신청 기한: {deadline_txt}" if deadline_txt else "",
            f"신청 방법: {crawler.clean(s.get('신청방법') or '')}",
        ) if x and not x.endswith(": "))
        url = s.get("상세조회URL") or f"https://www.gov.kr/portal/rcvfvrSvc/dtlEx/{sid}"
        found.append({
            "title": f"[{org}] {name}" if org else name,
            "url": url, "date": d,
            "deadline": deadline_of(deadline_txt),
            "key": f"gov24|{sid}", "tkey": None, "change": body[:1500], "kind": "gov24",
        })
    return found


# ================================================================ 공공기관 채용(잡알리오) — 체험형 인턴·일경험
# 재정경제부_공공기관 채용정보 조회서비스 (공공데이터포털 15125273, apis.data.go.kr/1051000/recruitment/list).
# 같은 DATA_GO_KR_KEY 를 쓴다. 진행 중(ongoingYn=Y) 공고를 받아 제목·고용유형으로 거른다.
ALIO = "https://apis.data.go.kr/1051000/recruitment/list"
ALIO_ROWS = 100
ALIO_MAX_PAGES = 20


def _ymd8(v) -> str:
    v = str(v or "")
    return f"{v[:4]}-{v[4:6]}-{v[6:8]}" if re.fullmatch(r"\d{8}", v) else ""


def crawl_alio(src: dict, session: requests.Session, delay: float) -> list[dict]:
    key = api_key()
    if not key:
        raise RuntimeError("DATA_GO_KR_KEY 비밀값이 없다. 저장소 Settings → Secrets → Actions 에 넣을 것")
    if not crawler.robots_allows(ALIO, session):
        raise PermissionError(f"robots.txt 가 수집을 막고 있다: {ALIO}")
    rows: list[dict] = []
    for page in range(1, ALIO_MAX_PAGES + 1):
        r = session.get(ALIO, params={"serviceKey": key, "pageNo": page, "numOfRows": ALIO_ROWS,
                                      "ongoingYn": "Y", "resultType": "json"}, timeout=60)
        if r.status_code in (401, 403):
            raise PermissionError(f"인증키가 거절됐다 ({r.status_code}): {r.text[:120]}")
        r.raise_for_status()
        d = r.json()
        if str(d.get("resultCode", "200")) not in ("200", "0", "00"):
            raise RuntimeError(f"API 오류 {d.get('resultCode')}: {d.get('resultMsg')}")
        got = [x.get("item", x) if isinstance(x, dict) else {} for x in d.get("result") or []]
        rows += got
        time.sleep(delay)
        if not got or len(rows) >= int(d.get("totalCount") or 0):
            break
    inc = [str(k).lower() for k in src.get("include") or []]
    exc = [str(k).lower() for k in src.get("exclude") or []]
    req = [str(k).lower() for k in src.get("require") or []]   # 관심 분야: 제목·기관명·NCS 분야 중 하나에 있어야
    out = []
    for x in rows:
        sn, ttl = x.get("recrutPblntSn"), crawler.clean(x.get("recrutPbancTtl") or "")
        if not sn or not ttl:
            continue
        inst = crawler.clean(x.get("instNm") or "")
        text = ttl.lower()   # 고용유형 칸은 한 공고에 여러 유형(기간제+청년인턴)을 함께 적어 기간제 채용이 섞이므로 제목만 본다
        if inc and not any(crawler.kw_in(k, text) for k in inc):
            continue
        if any(crawler.kw_in(k, text) for k in exc):
            continue
        field = " ".join([ttl, inst, str(x.get("ncsCdNmLst") or "")]).lower()
        if req and not any(crawler.kw_in(k, field) for k in req):
            continue
        body = "\n".join(v for v in (
            f"기관: {inst}" if inst else "",
            f"고용 유형: {crawler.clean(x.get('hireTypeNmLst') or '')}",
            f"채용 인원: {x.get('recrutNope')}" if x.get("recrutNope") else "",
            f"근무지: {crawler.clean(x.get('workRgnNmLst') or '')}",
            f"분야(NCS): {crawler.clean(x.get('ncsCdNmLst') or '')}",
            f"공고 기간: {_ymd8(x.get('pbancBgngYmd'))} ~ {_ymd8(x.get('pbancEndYmd'))}",
        ) if v and not v.endswith(": "))
        out.append({
            "title": f"[{inst}] {ttl}" if inst else ttl,
            "url": x.get("srcUrl") or f"https://job.alio.go.kr/recruitview.do?idx={sn}",
            "date": _ymd8(x.get("pbancBgngYmd")),
            "deadline": _ymd8(x.get("pbancEndYmd")),
            "key": f"alio|{sn}", "tkey": None, "change": body[:1500], "kind": "gov24",
        })
    return out


# ================================================================ OpenAlex — 관심 분야 새 논문 (대학원 준비)
# 공개 API(https://api.openalex.org/works). 키 없이도 되고(하루 무료 사용량이 작다), 있으면 Secret OPENALEX_API_KEY.
# 데이터는 CC0. 제목·학술지·저자 이름·DOI 링크만 쓴다. 이메일(mailto)은 보내지 않는다(개인정보).
OA_API = "https://api.openalex.org/works"
OA_FIELDS = "subfields/2205|subfields/2215"   # 토목·구조공학 | 건축·시공 (OpenAlex 분야 분류)
OA_DAYS = 45


def crawl_openalex(src: dict, session: requests.Session, delay: float) -> list[dict]:
    if not crawler.robots_allows(OA_API, session):
        raise PermissionError(f"robots.txt 가 수집을 막고 있다: {OA_API}")
    from datetime import timedelta
    since = (date.today() - timedelta(days=int(src.get("days") or OA_DAYS))).isoformat()
    key = os.environ.get("OPENALEX_API_KEY", "").strip()
    per = max(1, min(25, int(src.get("per_query") or 10)))
    out, seen = [], set()
    for q in src.get("queries") or []:
        params = {"filter": f"title_and_abstract.search:{q},from_publication_date:{since},type:article,language:en|ko|ja,primary_topic.subfield.id:{src.get('fields') or OA_FIELDS}",
                  "sort": "publication_date:desc", "per_page": per,
                  "select": "id,doi,display_name,publication_date,primary_location,authorships,cited_by_count,open_access"}
        if key:
            params["api_key"] = key
        r = session.get(OA_API, params=params, timeout=40)
        if r.status_code == 429:
            raise RuntimeError("OpenAlex 하루 무료 사용량을 넘었다. 키(OPENALEX_API_KEY)를 넣거나 queries 를 줄일 것")
        r.raise_for_status()
        for w in r.json().get("results") or []:
            wid = str(w.get("id") or "").rsplit("/", 1)[-1]
            ttl = crawler.clean(w.get("display_name") or "")
            if not wid or not ttl or wid in seen:
                continue
            seen.add(wid)
            srcj = ((w.get("primary_location") or {}).get("source") or {}).get("display_name") or ""
            names = [crawler.clean(((a.get("author") or {}).get("display_name")) or "") for a in w.get("authorships") or []]
            names = [n for n in names if n]
            body = "\n".join(x for x in (
                f"학술지: {srcj}" if srcj else "",
                f"저자: {', '.join(names[:4])}{' 외' if len(names) > 4 else ''}" if names else "",
                f"인용 {w.get('cited_by_count', 0)}회" + (" · 오픈 액세스(무료로 읽을 수 있음)" if (w.get("open_access") or {}).get("is_oa") else ""),
                f"검색어: {q}",
            ) if x)
            out.append({"title": f"[{srcj[:30]}] {ttl}" if srcj else ttl,
                        "url": w.get("doi") or str(w.get("id")), "date": str(w.get("publication_date") or "")[:10],
                        "deadline": "", "key": f"oa|{wid}", "tkey": None, "change": body[:1200], "kind": "gov24"})
        time.sleep(delay)
    return out
