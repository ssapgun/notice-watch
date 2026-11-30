"""
일정 캘린더 (시험·공모전·방학 프로그램·학사 기간)

- schedule.json: 날짜가 정해진 일정 (웹 '일정' 탭과 구글 캘린더가 함께 고친다. gcal_sync.py 가 '구글 캘린더 동기화' 버튼으로 맞춘다).
- config.yaml 의 exams: 날짜가 아직 없는 시험·공모전 카드 (status: 상시·미발표·미정).
- config.yaml 의 academic_calendar: 학사 공지(복학·수강신청·등록 등)에서 기간을 자동으로 뽑아 일정에 더한다.
- docs/calendar.ics 로 내보내 구글 캘린더에서 'URL로 추가'해 구독할 수 있다.
- 텔레그램이 켜져 있으면 접수 마감·시험 며칠 전에 한 번씩 알린다.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date, datetime, timedelta
from pathlib import Path

import crawler

# 일정 종류별 미리 알림 (며칠 전). config.yaml 의 calendar_alert_days 로 바꿀 수 있다
DEFAULT_ALERT_DAYS = {"접수 시작": [0], "접수 마감": [3, 0], "시험": [7, 1], "결과 발표": [0], "공지 기간": [3, 0], "행사": [7, 1]}

FULL = re.compile(r"(20\d{2})\s*[.\-/년]\s*(\d{1,2})\s*[.\-/월]\s*(\d{1,2})\s*[.일]?")
MD_WEEK = re.compile(r"(\d{1,2})\s*[.\-/월]\s*(\d{1,2})\s*[.일]?\s*\(\s*[월화수목금토일]")
RANGE_SEP = re.compile(r"^\s*\)?\s*(?:\(\s*[월화수목금토일]\s*\))?\s*(?:\d{1,2}\s*:\s*\d{2})?\s*[~∼–-]")
# 기간 뒤쪽이 연도·요일 없이 '~ 1월 8일' / '~ 11. 6.' 로만 적힌 경우
RANGE_TAIL = re.compile(r"^\s*\)?\s*(?:\(\s*[월화수목금토일]\s*\))?\s*(?:\d{1,2}\s*:\s*\d{2})?\s*[~∼–-]\s*(\d{1,2})\s*[.\-/월]\s*(\d{1,2})")


def _d(y: int, m: int, d: int) -> date | None:
    try:
        return date(y, m, d)
    except ValueError:
        return None


def find_periods(text: str, base_year: int) -> list[tuple[date, date]]:
    """'2026. 11. 2.(월) ~ 11. 6.(금)', '2026.11.02 ~ 2026.11.06' 같은 기간을 찾는다.
    연도가 없는 날짜는 요일 표시 '(월)' 이 붙은 것만 인정한다 (오인식 방지)."""
    marks = []
    for m in FULL.finditer(text):
        dd = _d(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        if dd:
            marks.append((m.start(), m.end(), dd))
    for m in MD_WEEK.finditer(text):
        if any(s <= m.start() < e for s, e, _ in marks):
            continue
        dd = _d(base_year, int(m.group(1)), int(m.group(2)))
        if dd:
            marks.append((m.start(), m.end(), dd))
    marks.sort()
    out = []
    i = 0
    while i < len(marks):
        s, e, start = marks[i]
        end = start
        if i + 1 < len(marks) and len(text[e:marks[i + 1][0]]) <= 25 and RANGE_SEP.search(text[e:marks[i + 1][0]]):
            end = marks[i + 1][2]
            i += 1
        else:
            t = RANGE_TAIL.match(text[e:e + 40])
            if t:
                end = _d(start.year, int(t.group(1)), int(t.group(2))) or start
        if end < start:   # 12월 ~ 1월
            end = _d(start.year + (1 if end.month < start.month else 0), end.month, end.day) or start
            if end < start:
                end = start
        out.append((start, end))
        i += 1
    return out


SCHEDULE = Path(__file__).resolve().parent / "schedule.json"
EVENT_FIELDS = ("exam", "category", "label", "type", "date", "start", "time", "url", "note")


def load_schedule(path: Path | None = None) -> dict:
    p = path or SCHEDULE
    if not p.exists():
        return {"events": [], "hidden_auto": []}
    d = json.loads(p.read_text(encoding="utf-8"))
    d.setdefault("events", [])
    d.setdefault("hidden_auto", [])
    return d


def save_schedule(d: dict, path: Path | None = None) -> None:
    p = path or SCHEDULE
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    tmp.replace(p)


def exam_events(cfg: dict, sched: dict | None = None) -> list[dict]:
    """schedule.json 의 일정 (삭제 기록 제외)."""
    sched = sched if sched is not None else load_schedule()
    out = []
    for ev in sched["events"]:
        if ev.get("deleted") or not ev.get("date"):
            continue
        e = {k: str(ev.get(k) or "") for k in EVENT_FIELDS}
        e["type"] = e["type"] or "일정"
        e.update(id=ev["id"], remind=ev.get("remind"), auto=False, origin=ev.get("origin", "site"))
        out.append(e)
    return out


def academic_events(store: crawler.Store, cfg: dict, today: date) -> list[dict]:
    """학사 공지에서 신청 기간을 뽑는다. 제목에 keywords 중 하나가 든 글만, 끝나는 날이 오늘 이후인 기간만."""
    ac = cfg.get("academic_calendar") or {}
    sources, kws = ac.get("sources") or [], ac.get("keywords") or []
    if not sources or not kws:
        return []
    ok = crawler.visible_filter(cfg)
    q = ",".join("?" * len(sources))
    with store.lock:
        rows = [dict(r) for r in store.db.execute(
            f"SELECT grp, source, date, title, title_ko, url, summary, kind FROM items WHERE source IN ({q})", sources).fetchall()]
    out, seen = [], set()
    for r in rows:
        if not ok(r) or not any(k in r["title"] for k in kws):
            continue
        pts = json.loads(r["summary"]) if r.get("summary") else []
        text = r["title"] + "\n" + "\n".join(pts)
        base = int((r["date"] or str(today))[:4])
        n_found = 0
        for start, end in find_periods(text, base):
            if n_found >= 3:   # 한 공지에서 최대 3개 기간
                break
            if end < today or end > today + timedelta(days=200):
                continue
            key = (r["url"], end)
            if key in seen:
                continue
            seen.add(key)
            n_found += 1
            title = re.sub(r"^\s*\[[^\]]{1,10}\]\s*", "", r["title"])
            out.append({
                "exam": title, "category": "학사", "label": "",
                "type": "공지 기간", "date": end.isoformat(), "time": "",
                "start": start.isoformat() if start != end else "",
                "url": r["url"], "note": "공지 본문에서 자동으로 뽑은 기간이다. 원문으로 확인할 것.",
                "remind": None, "auto": True,
            })
    return out


def auto_id(e: dict) -> str:
    return hashlib.md5(f"{e['exam']}|{e['label']}|{e['type']}|{e['date']}".encode()).hexdigest()[:12]


def all_events(store: crawler.Store, cfg: dict, today: date | None = None, sched: dict | None = None) -> list[dict]:
    """사이트·구글 캘린더에 실을 일정 전체: schedule.json + 학사 공지 자동 기간(숨긴 것·직접 고친 것 제외)."""
    today = today or date.today()
    sched = sched if sched is not None else load_schedule()
    evs = exam_events(cfg, sched)
    taken = {e["id"] for e in sched["events"]} | set(sched.get("hidden_auto") or [])
    for e in academic_events(store, cfg, today):
        e["id"] = auto_id(e)
        if e["id"] not in taken:   # 웹·구글에서 지웠거나 고쳐서 schedule.json 으로 옮긴 자동 일정은 뺀다
            evs.append(e)
    return sorted(evs, key=lambda e: (e["date"], e["time"] or "99"))


def undated(cfg: dict) -> list[dict]:
    """날짜 없는 카드. until(YYYY-MM-DD)이 지나면 status 를 '참고(지난 일정)'로 바꿔 보여 준다 (config 는 그대로)."""
    today = datetime.now().strftime("%Y-%m-%d")
    out = []
    for ex in cfg.get("exams") or []:
        if not ex.get("status"):
            continue
        st = ex["status"]
        if ex.get("until") and str(ex["until"]) < today:
            st = "참고(지난 일정)"
        out.append({"name": ex["name"], "category": ex.get("category", ""), "status": st,
                    "note": ex.get("note", ""), "url": ex.get("url", "")})
    return out


# ---------------------------------------------------------------- 구글 캘린더 구독용 .ics
def _esc(s: str) -> str:
    return str(s).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def _fold(line: str) -> str:
    b = line.encode("utf-8")
    if len(b) <= 74:
        return line
    parts, cur = [], b""
    for ch in line:
        c = ch.encode("utf-8")
        if len(cur) + len(c) > 73:
            parts.append(cur.decode("utf-8"))
            cur = b""
        cur += c
    parts.append(cur.decode("utf-8"))
    return "\r\n ".join(parts)


def build_ics(events: list[dict], name: str = "공지·입시 감시 일정", cfg: dict | None = None) -> str:
    """구독용 달력. 텔레그램 미리 알림과 같은 규칙(종류별 며칠 전, 일정의 remind)으로 알림(VALARM)을 넣는다.
    알림 시각은 그날 09:00(한국). 알림을 실제로 울릴지는 달력 앱이 정한다(구독 달력의 알림을 무시하는 앱도 있다)."""
    days_map = {**DEFAULT_ALERT_DAYS, **((cfg or {}).get("calendar_alert_days") or {})}
    stamp = "20260101T000000Z"   # 내용이 같으면 파일도 같게 (매시간 동기화가 빈 커밋을 만들지 않게)
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//notice-watch//exam-calendar//KO",
             "CALSCALE:GREGORIAN", "METHOD:PUBLISH", f"X-WR-CALNAME:{_esc(name)}", "X-WR-TIMEZONE:Asia/Seoul",
             "REFRESH-INTERVAL;VALUE=DURATION:PT6H", "X-PUBLISHED-TTL:PT6H"]   # 공지 확인 주기(6시간)에 맞춰 다시 읽어 가라는 힌트
    for e in events:
        d = date.fromisoformat(e["date"])
        start = date.fromisoformat(e["start"]) if e.get("start") else d
        title = f"[{e['type']}] {e['exam']}" + (f" {e['label']}" if e["label"] else "") + (f" {e['time']}" if e["time"] else "")
        desc = "\n".join(x for x in [e.get("note", ""), e.get("url", "")] if x)
        lines += ["BEGIN:VEVENT", f"UID:{e['id']}@notice-watch", f"DTSTAMP:{stamp}",
                  f"DTSTART;VALUE=DATE:{start:%Y%m%d}", f"DTEND;VALUE=DATE:{d + timedelta(days=1):%Y%m%d}",
                  f"SUMMARY:{_esc(title)}", f"DESCRIPTION:{_esc(desc)}"]
        if e.get("url"):
            lines.append(f"URL:{e['url']}")
        if e.get("remind") is None or e["type"] in (e["remind"] or []):
            for n in days_map.get(e["type"], []):
                when = d - timedelta(days=n)   # 09:00 KST = 00:00 UTC
                lines += ["BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{_esc(('오늘' if n == 0 else f'D-{n}') + ' ' + title)}",
                          f"TRIGGER;VALUE=DATE-TIME:{when:%Y%m%d}T000000Z", "END:VALARM"]
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    return "\r\n".join(_fold(l) for l in lines) + "\r\n"


# ---------------------------------------------------------------- 텔레그램 미리 알림
def due_reminders(store: crawler.Store, cfg: dict, events: list[dict], today: date | None = None) -> list[tuple[dict, int]]:
    """오늘 보내야 할 (일정, 며칠 전) 목록. 한 번 보낸 것은 meta 에 기록해 다시 보내지 않는다."""
    today = today or date.today()
    days_map = {**DEFAULT_ALERT_DAYS, **(cfg.get("calendar_alert_days") or {})}
    out = []
    for e in events:
        if e.get("remind") is not None and e["type"] not in (e["remind"] or []):
            continue
        left = (date.fromisoformat(e["date"]) - today).days
        for n in days_map.get(e["type"], []):
            # 정확히 n일 전이거나, 확인이 늦게 돌아 지나쳤으면 그다음 확인에서 (아직 날짜 전이면) 보낸다
            if 0 <= left <= n and not store.get_meta(f"rem|{e['id']}|{n}"):
                out.append((e, left))
                break
    return out


def mark_sent(store: crawler.Store, cfg: dict, sent: list[tuple[dict, int]]) -> None:
    days_map = {**DEFAULT_ALERT_DAYS, **(cfg.get("calendar_alert_days") or {})}
    for e, left in sent:
        for n in days_map.get(e["type"], []):
            if left <= n:   # 이 시점까지의 알림은 모두 보낸 것으로
                store.set_meta(f"rem|{e['id']}|{n}", crawler.now_str())


def reminder_text(items: list[tuple[dict, int]], site_url: str = "") -> str:
    parts = [f"[공지·입시 감시] 다가오는 일정 {len(items)}건"]
    for e, left in items:
        dday = "오늘" if left == 0 else f"D-{left}"
        title = f"{e['exam']}" + (f" {e['label']}" if e["label"] else "")
        parts.append(f"{dday} · {e['type']} · {e['date']}{(' ' + e['time']) if e['time'] else ''}\n{title}"
                     + (f"\n{e['url']}" if e.get("url") else ""))
    if site_url:
        parts.append(site_url)
    return "\n\n".join(parts)
