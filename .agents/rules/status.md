---
trigger: always_on
---

# 지금 상태 (작업 전에 읽고, PR 마다 고친다)

> 마지막 갱신: 2026-12-23 · Claude (KHU INSIDE 추가)
> 규칙: 50줄 이내로 유지한다. 바뀐 내역은 `git log`·PR 에 맡기고, 여기에는 **지금 열린 것·다음 할 일·일부러 안 한 것·알려진 문제**만 둔다. 병합하는 PR 안에서 이 파일도 고친다. 두 에이전트가 동시에 고쳐 충돌하면 양쪽 줄을 모두 남기고, 병합된 PR 줄만 지운다.

## 지금 열린 PR (이 파일을 고치기 전에 GitHub 'Pull requests' 와 맞춰 볼 것)
| PR | 브랜치 | 건드리는 파일 | 비고 |
|---|---|---|---|
| #54 | `claude/confident-euler-htxgjo` | `khu.py`·`khu/`·`KHU 실행.bat`(새 파일), AGENTS.md, README.md | KHU INSIDE: 내 PC 전용 |

- 같은 파일을 고치는 PR 이 열려 있으면 그게 병합된 뒤에 시작한다(`.agents/rules/workflow.md` 1-2).

## 다음 할 일 (사용자가 정한 순서)
1. (없음 — 사용자가 다음 작업을 정하면 여기에 적는다)

## 일부러 안 한 것 (사용자 결정, 다시 제안하지 말 것)
- **J-STAGE WebAPI**: 이용규약 제3조 5항(받은 정보를 24시간 넘게 저장 금지)이 우리 저장 구조(notices.db·data.json 커밋)와 맞지 않아 넣지 않는다. 일본 논문은 OpenAlex 로 본다. **KAKEN** 은 CiNii 앱 ID(appid) 등록이 필요해 보류.
- **공지 제목·본문 번역 꺼 둠**: `ANTHROPIC_API_KEY` 를 넣지 않았다(2026-12-07 "일단은 번역없이"). 코드는 이미 있다(summarize.py → title_ko). 무료 구글 번역 웹 호출은 원칙 4 위반이라 쓰지 않는다.
- **휴대폰 하단 고정 메뉴**: #47 에서 하지 않았다. 위쪽 탭 가로 스크롤로 둔다.
- **미니PC 상시 대시보드(벽걸이 모드·식단/운동 탭)**: 2027년 자취 때 다시 이야기하기로 미뤘다. 식단·운동 같은 건강 정보는 공개 저장소에 올리지 않는다.
- **자취방·집세 관련 API**(전월세 실거래가·LH 임대): 필요 없다고 했다.
- **한국장학재단·KFAS·건설근로자공제회 자동 확인**: 시간 초과 또는 robots.txt 금지 → 바로가기만.
- **KHU INSIDE 웹 공개**: 내 PC 에서만 연다(2026-12-23). `docs/` 에 넣지 않는다.

## 알려진 문제
- **내 PC 동기화(web_skip) 11/8 이후 없음**: 집 노트북에 `local_sync_register.ps1` 등록을 아직 안 했다. 대한토목학회·건설기술교육원·DAAD 등 6곳이 상태표에서 경고로 뜬다.
- **GitHub 서버 → 국내 사이트 시간 초과·SSL 오류(12/7 01:11 기준)**: KAIST 건설및환경공학과(ConnectTimeout), 국립국제교육원(ConnectTimeout), 스마트건설 창업 공모전(SSLError). 재시도 1회는 이미 있다(crawler.fetch_static). 며칠 이어지면 web_skip 으로 옮길지 사용자에게 묻는다.
- **한국지반공학회 게시판**: 글 목록을 자바스크립트(article.json)로 불러와 고정 공지 1건만 읽힌다. 원칙 4 때문에 JSON 직접 호출은 하지 않는다. 처리 방법 미정.
- **원격 브랜치 정리**: 병합된 브랜치가 원격에 남아 있다. 클라우드(Claude) 환경은 브랜치 삭제가 막혀 있어 사용자가 노트북에서 지운다. Settings → General → 'Automatically delete head branches' 를 켜 두면 앞으로 자동.

## 비밀값 상태 (값은 절대 적지 않는다. 실행 기록으로 추정한 것이라 바뀌면 고칠 것)
- 있음: `DATA_GO_KR_KEY`(보조금24·잡알리오)
- 없음: `ANTHROPIC_API_KEY`(번역·정리 꺼 둠), `TELEGRAM_BOT_TOKEN`·`TELEGRAM_CHAT_ID`(알림·아침 브리핑 전송 꺼짐), `GOOGLE_SERVICE_ACCOUNT`·`GOOGLE_CALENDAR_ID`(구글 캘린더 동기화 꺼짐)
