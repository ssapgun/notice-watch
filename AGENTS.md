# 공지·입시 감시 대시보드 — 에이전트 작업 안내

이 프로젝트를 수정하는 AI 에이전트(Cursor, Claude, Gemini CLI, Antigravity 등)가 먼저 읽는 문서다. Gemini CLI 는 `.gemini/settings.json` 의 `context.fileName` 으로, Antigravity 는 워크스페이스의 `AGENTS.md` 와 `.agents/rules/*.md` 를 자동으로 읽는다. 브랜치·PR·확인 순서 같은 **작업 방식은 `.agents/rules/workflow.md`** 에 있다(여러 에이전트가 번갈아 고치므로 꼭 따른다). **지금 상태**(열린 PR·다음 할 일·일부러 안 한 것·알려진 문제)는 `.agents/rules/status.md` 에 있고, PR 마다 고친다.

## 무엇을 하는 프로그램인가
학교 공지와 국내외 대학원 입시 페이지를 주기적으로 확인해 새 글과 페이지 변경을 한 화면에 모아 보여주는 **로컬 웹 대시보드**.
사용자 관심 분야: 구조공학 중 **기초·지반**, **모듈러(OSC) 공기 단축**. 감시 대상은 이 분야 연구실이 실제로 있는 학과만 둔다. 미국(해외 › 미국)은 **강구조·모듈러** 연구실이 있는 학과를 기준으로 한다(2026-11-24 사용자 결정). 해외 분류의 소분류는 일본·독일·미국·유학장학이고 싱가포르는 다루지 않는다.

## 구조
| 파일 | 역할 |
|---|---|
| `crawler.py` | 크롤링 엔진. 저장소(`Store`, SQLite), 게시판 파싱(`parse_list`; 첫 페이지에서 `row_selector` 가 행을 하나도 못 찾으면 `EmptyListError` 로 실패 처리해 상태·3회 연속 실패 알림에 남긴다. 행은 있는데 글이 필터로 0건이면 정상. 날짜 칸 전체가 '26.09.18' 같은 두 자리 연도면 20YY 로 읽는다. 마감일: 대상의 `deadline_selector` 칸(콘테스트코리아 `.date .step-1` '접수 10.19~10.30', 위비티 `div.day` 'D-8')을 `parse_deadline(nearest=True)` 로 읽어 items.deadline 에 저장하고, 없으면 build_site.py 가 제목의 '(~11/20)'·'~2026.7.10' 에서 뽑는다(제목에는 D-n 을 쓰지 않음). 사이트는 D-n·~월.일·'마감' 표시와 '마감 지난 글 숨기기'), 페이지 변경 감지(`crawl_watch`), 설정 편집(`upsert_source` 등), 미리보기(`test_source`), 구조 추정(`guess_board`) |
| `summarize.py` | 공지 정리·번역. 상세 페이지 본문(`detail_selector`)을 뽑아 Claude API(`ANTHROPIC_API_KEY`)로 한국어 정리, 키가 없으면 발췌. 첨부파일은 읽지 않는다 |
| `notify.py` | 텔레그램 알림. TELEGRAM_BOT_TOKEN·TELEGRAM_CHAT_ID 가 있을 때만 핵심 키워드 새 글과 3회 연속 실패 대상을 보낸다 |
| `calendar_events.py` | 일정(날짜 없는 카드 config exams 는 `until` 이 지나면 '참고(지난 일정)'로 보인다): schedule.json + 학사 공지 기간 추출 → data.json calendar, docs/calendar.ics(텔레그램과 같은 규칙의 알림 VALARM 포함, 09:00), 텔레그램 미리 알림(meta 로 중복 방지). 날짜 없는 카드는 config exams |
| `briefing.py`, `briefing.yaml`, `.github/workflows/briefing.yml` | 아침 브리핑(매일 7시: 바깥 예약(cron-job.org)이 6:57 에 workflow_dispatch 를 `mode=scheduled` 로 부른다. GitHub 예약은 몇 시간씩 밀려 7:10·8:10 예비로만 둔다. `--scheduled` 는 6:50 전이면 건너뛰고 briefing.json 의 `scheduled_done` 으로 하루 한 번만 보낸다): Open-Meteo 날씨·미세먼지(키 없음), briefing.yaml 의 RSS 밤사이 뉴스(제목·출처·링크만, robots.txt 확인·피드 사이 대기), 오늘·다가오는 일정(calendar_events), ANTHROPIC_API_KEY 있으면 헤드라인 기반 '밤사이 핵심'. → docs/data/briefing.json(사이트 '브리핑' 탭, #briefing), docs/data/briefing/날짜.json(14일), 텔레그램 요약. 설정은 config.yaml 과 분리 |
| `gcal_sync.py`, `.github/workflows/gcal.yml` | 구글 캘린더 전용 캘린더와 schedule.json 양방향 동기화(자동 실행 없음. 웹 일정 탭의 동기화 버튼 또는 Run workflow 로만). 서비스 계정(GOOGLE_SERVICE_ACCOUNT·GOOGLE_CALENDAR_ID). 상태는 data/gcal_state.json |
| `schedule.json` | 날짜가 정해진 일정 저장소. 웹 '일정' 탭이 GitHub API 로, 동기화 작업이 구글 쪽 변경으로 고친다. deleted:true 는 삭제 기록, hidden_auto 는 숨긴 자동 일정 |
| `app.py` | 파이썬 표준 라이브러리 웹서버(`ThreadingHTTPServer`). `127.0.0.1:8765`. API 와 자동 확인 스레드 |
| `static/index.html` | 화면 전체 (HTML+CSS+JS 한 파일, 빌드 도구 없음) |
| `config.yaml` | 감시 대상 목록. 화면에서 저장하면 `crawler.save_config` 가 다시 쓴다 |
| `notices.db`, `page_snapshots/` | PC 대시보드가 실행 중 만드는 데이터. 커밋 대상 아님 |
| `build_site.py`, `.github/workflows/crawl.yml` | 웹 버전: GitHub Actions 가 6시간마다 실행, 결과를 `data/`(커밋됨)와 `docs/data/data.json` 에 저장 |
| `docs/index.html` | 웹 버전 화면 (GitHub Pages). 상위 탭 6개(2026-12-07 Antigravity 시안): 오늘 요약(#dash, 소탭 아침 브리핑 #briefing·플래너 #planner) · 공지 보기 · 일정·마감(#cal) · 대학원·유학(#study, 소탭 내 스펙 #ready) · 관심 키워드(#kw: 대시보드 키워드 칸과 주제 켜기/끄기를 JS 로 옮겨 온다) · 설정(#settings, 헤더 ⚙). 소탭은 `#segbar`, 상위 탭 연결은 `TAB_PARENT`·`SEGS`. 상위 탭 순서는 끌어다 놓기(컴퓨터) 또는 설정 탭 '탭 순서'의 ↑↓로 바꾸고 localStorage `tabOrder` 에 저장한다(`TOP_TABS`·`applyTabOrder`). 헤더는 한 줄(로고·새 글 배지·최종 확인·지금 확인·라이트/다크(`theme` 저장)·⚙). 공지 보기의 필터 칩(`#pills`)은 왼쪽 체크박스(fUnread·fClosed·fStar·fHl)를 켜고 끄며, '바로가기 ▾'는 config `links` 의 `cat` 으로 묶은 `#lstrip` 을 연다. 대시보드 '오늘 공부'는 오늘 끝낸 강의와 남은 배정을 체크박스로 보여 주고, 체크하면 플래너 탭과 같은 `plSetDone`(1.5초 모아 planner.json 커밋)으로 저장한다(GitHub 연결 필요). '현재 스펙'은 평점·어학·역량/자격·수상 2×2 칸. 카드 순서는 오늘 공부 → 마감 임박 → 신규 공지 → 현재 스펙. 감시 대상 관리는 '설정' 탭 아래에 있다. 그 안의 '키워드로 추가'는 콘테스트코리아 검색 결과(`list.php?Txt_word=키워드`)를 대상으로 만든다: 첫 페이지만, 제목에 키워드가 든 글만(include), 접수중·마감임박·접수예정만(`category_selector: .d-day .condition`), 선택자·제외어는 기존 콘테스트코리아 대상에서 복사. 읽음·별표는 브라우저 저장, 설정 수정은 GitHub API 로 config.yaml 커밋. `static/index.html` 과 CSS 를 맞춰 둔다 |
| `planner.py`, `docs/planner.js`, `docs/planner.json` | 자동 플래너('플래너' 탭). 강의 목차는 사용자가 붙여넣는다(로그인 수집 금지). 하루 배정·이월·소화율·마감 경고를 코드로 계산하고 AI 는 쓰지 않는다. 같은 계산이 planner.js(화면)와 planner.py(아침 브리핑)에 있어 함께 고친다. 진도는 planner.json 에 저장되며 공개 저장소라 공개된다 |
| `docs/readiness.json` | '내 스펙' 탭(예전 '지원 준비도')의 '프로그램별 지원 조건' 접이식 목록. 같은 탭의 기본 스펙·수강 과목·성적(`rdSpec`, `rdCourses`)은 브라우저에만 저장하고 저장소에 올리지 않는다. 평점은 편입 후 과목만, 재수강 전 성적은 뺀다. 합격 확률을 만들지 않는다. conditions 는 공고에서 확인한 조건만(출처 필수, 모르면 manual). 후기는 자동 수집하지 않고(링커리어 약관 제39조) 사용자가 읽고 넣은 익명 숫자와 링크만 samples 에 둔다. 표본 3명 미만이면 통계를 내지 않는다. 내 스펙·지원 결과는 브라우저에만 저장한다. 기기 사이 이동은 '파일로 내보내기/파일에서 불러오기'(대시보드 스펙 칸과 내 스펙 탭 위에 같은 버튼)로 하고, 저장할 때 `navigator.storage.persist()` 로 지우지 말라고 요청한다 |
| `benefits.py` | 정부 혜택 '지원 정책' 분류: 행정안전부 공공서비스(혜택) 공개 API(공공데이터포털 15113968, `api.odcloud.kr/api/gov24/v3` serviceList·supportConditions). config 대상 `type: gov24` 의 `regions`(지자체 혜택은 이 지역만, 비우면 전국 혜택만)·`birth_year`(지원조건 JA0110~JA0111 나이)·include/exclude(서비스명·목적·지원대상·분야)로 거른다. 지자체 판별은 `소관기관유형`(지방자치·자치단체·교육청 등)이나 기관 이름 끝 글자(시·도·군·구·교육청) 중 하나라도 맞으면 지자체로 본다(실데이터에서 유형 값만으로는 걸러지지 않았다), `regions` 의 광역 단위·교육청도 통과시킨다. 제외어는 서비스명에, 지원대상에는 서비스명에 포함어가 없을 때만 건다(우대 문구 오탐 방지). 나이는 생일 전후 둘 중 하나라도 맞으면 통과. 같은 혜택은 다시 받을 때 기한·내용을 갱신하고, 설정이 같으면 하루 한 번만 부른다(meta `gov24_day:`). 신청기한 → deadline. 키는 Secret `DATA_GO_KR_KEY`(Encoding·Decoding 키 모두 됨). 웹 편집 화면에서는 고치지 않고 config.yaml 에서 고친다. 같은 파일의 `crawl_alio`(config `type: alio`)는 '인턴·일경험' 분류: 재정경제부_공공기관 채용정보 조회서비스(공공데이터포털 15125273, `apis.data.go.kr/1051000/recruitment/list`, 같은 키)에서 진행 중 공고를 받아 제목에 체험형·인턴·일경험이 든 것만(채용형·전공의 제외), `require`(관심 분야 건설·AI·봉사 단어)는 제목·기관명·NCS 분야에서 본다, 공고 종료일 → deadline. 두 API 대상은 실행마다 이번 거르기에 남지 않은 예전 항목을 지운다(`Store.prune_source`, 별표 제외) |
| `benefits.crawl_openalex` | '논문·연구' 분류: OpenAlex 공개 API(api.openalex.org/works, 데이터 CC0). config `type: openalex` 의 `queries`(OpenAlex 검색식, 검색어마다 최신 `per_query` 건), `days`(최근 며칠), `fields`(기본 토목·구조 2205·건축·시공 2215). 영어·한국어·일본어 학술 논문만, 하루 한 번(meta `gov24_day:`), 예전 항목은 지우지 않고 보관 기간으로 정리. 키는 선택(Secret `OPENALEX_API_KEY`), 이메일(mailto)은 보내지 않는다. J-STAGE WebAPI 는 규약 제3조 5항(24시간 넘게 저장 금지) 때문에 쓰지 않는다 |
| `local_titles.py` | config.yaml 의 `web_skip`(GitHub 서버에서 접속이 막히는 대상)을 내 PC에서 읽어 `manual_items` 에 제목을 넣는다. build_site.py 는 web_skip 대상을 건너뛰고 manual_items 를 공지 목록에 보여 준다. `local_sync.bat`(최신본 받기 → local_titles.py → 바뀌었을 때만 config.yaml 커밋·푸시)를 `local_sync_register.ps1` 로 작업 스케줄러에 등록해 하루 두 번 자동으로 돈다(집의 개인 노트북에서만. `local_sync_guard.ps1` 이 등록 때 컴퓨터 이름·와이파이를 보여 주고 '집' 확인을 받아 `local_sync.allow`(gitignore)에 저장하고, 실행 때 같은 PC·와이파이가 아니면 건너뛴다). 공개 저장소라 self-hosted runner 는 쓰지 않는다. data.json 의 `web_skip`(대상별 마지막 동기화 시각)으로 상태표에 '내 PC 동기화'를 보이고 3일 넘으면 경고한다 |
| `docs/words.json` | 공지 보기·브리핑 탭 '오늘의 단어'(웹 버전만): AI·코딩, 건설, 일본어 단어(JLPT N5~N4), 일본어 문장. 날짜마다 묶음별로 돌아가며 보여 준다. 손으로 고친다 |
| `docs/curriculum_ae.json` | '대학원·유학 › 졸업요건' 소탭(#grad, 웹 버전만): 건축공학과 2025학년도 교육과정(책자 109~124쪽: 졸업 130학점, 단일전공 전공기초 21·필수 18·선택 40=79, 다전공 54, 부전공 21, 편성표 38과목의 학년·학기·학점, 선수과목, 전공능력, 영어강의 3과목(편입생 1)·SW 6학점(편입생 제외)·졸업논문(응용설계로 인정) 규정). 계산은 브라우저에서만 하고 입력은 '내 스펙' 수강 과목(rdCourses)을 쓴다: 과목 이름이 교육과정과 같으면 그 이수구분, 아니면 내가 적은 이수구분. 설정(이수 방식·편입생·영어강의 수·SW 학점)은 localStorage `gradOpt`. 공식 판정이 아니라는 안내를 둔다. 손으로 고친다 |
| `docs/study_abroad.json` | '유학 일정' 탭(웹 버전만, 독일·일본·미국. 싱가포르는 다루지 않는다. 미국은 감시 대상 6곳 중 공식 페이지에 날짜가 있는 5곳, Georgia Tech·Michigan 은 pending): 대학원 입시·장학의 출원 시기를 향후 12개월 막대로 보여 준다. 날짜는 공식 페이지에 적힌 것만 넣고 `basis`(근거)와 `checked`(확인일)를 꼭 적는다. 근거 없는 날짜는 넣지 말고 `pending` 에 둔다. `md`(매년 같은 달·일)는 '정기', `iso`(실제 날짜)가 지나면 내년 같은 날짜를 '예상'으로 잇고, `approx` 는 '대략'이다. `source`(data.json 의 감시 대상 이름)를 적으면 그 대상에서 최근 수집된 공지 제목도 함께 보여 준다. 손으로 고친다 |
| `khu.py`, `khu/`, `KHU 실행.bat` | 'KHU INSIDE'(내 PC 전용, `python khu.py` → `127.0.0.1:8766`. 2026-12-23 사용자 결정으로 웹에 공개하지 않으니 `docs/` 아래로 옮기지 않는다): 대시보드와 별개인 학생용 비공식 화면. 전체 공지·졸업요건·신청 가이드·수업·국제·저장한 공지. 웹 대시보드의 최신 data.json(못 받으면 `docs/data/data.json`)의 '경희대' 분류와 `docs/curriculum_ae.json` 만 읽고 따로 수집하지 않는다. 신청 가이드는 절차를 지어내지 않고 `GUIDES` 정규식으로 최신 공식 공지를 찾아 붙인다. 기록은 localStorage `khu.*`. 색·교표(`logo.png`)는 경희대 UI 규정(khu.ac.kr UI 페이지) 값이고 교표는 가로 38px 미만으로 줄이거나 색·비율을 바꾸지 않는다. '비공식' 문구와 noindex 를 지우지 않는다 |

## 실행 / 확인
```
pip install -r requirements.txt
python app.py              # 대시보드
python crawler.py          # 화면 없이 한 번 확인
python crawler.py --export # 엑셀로 내보내기
```

## 반드시 지킬 원칙 (변경 금지)
1. 매 요청 전 robots.txt 확인(`robots_allows`). 금지된 사이트는 추가하지도, 우회하지도 않는다.
2. 요청 사이 대기(`delay_seconds`, 기본 2초)를 줄이지 않는다.
3. User-Agent 에 크롤러임을 밝힌다(`USER_AGENT`). 브라우저로 위장하지 않는다.
4. 로그인, 캡차 우회, 비공개·내부 API 호출, IP 우회를 하지 않는다. 공개 목록 페이지만 읽는다.
5. 서버는 `127.0.0.1` 에만 연다. POST 는 `X-Dashboard: 1` 머리글과 Origin 검사(`Handler.allowed`)를 통과해야 한다. 이 검사를 지우지 않는다.
6. 개인 용도. 수집한 내용을 재배포하는 기능을 넣지 않는다. 웹 버전에는 원문 전문이 아니라 짧은 정리와 원문 링크만 올린다.
7. API 키는 환경변수·GitHub Secret 으로만 받는다. 코드·config.yaml·data.json 에 쓰지 않는다.

## 코드 규칙
- `main` 브랜치에 직접 푸시하지 않는다. 기능·수정마다 별도 브랜치를 만들어 커밋·푸시한 뒤 PR 로 올리고 사용자 확인 후 병합한다.
- 의존성은 `requirements.txt` 의 5개만 쓴다 (google-auth 는 구글 캘린더 동기화용, 사용자 승인). 새 패키지가 꼭 필요하면 이유를 적고 사용자에게 먼저 묻는다.
- 화면 문구와 오류 메시지는 한국어, 평서문("~했다", "~할 것").
- 한 사이트가 실패해도 전체 확인은 계속돼야 한다 (`run_crawl` 의 try/except 유지).
- 설정 저장은 반드시 `save_config` 를 거친다 (.bak 백업과 원자적 쓰기 때문).
- 새 감시 대상을 넣을 때는 공식 교수·연구실 목록에서 기초·지반 또는 모듈러 연구실을 확인하고, `note` 에 근거를 적는다.
- 진로용 분류(공모전·대외활동·건설 교육·AI·코딩 교육·외부장학·봉사활동·자격증)는 사용자 진로(시공사 → CM/PM·구조설계·시행사 또는 대학원)에 맞는 것만 include/exclude 로 거른다. 모음 사이트(콘테스트코리아·위비티·드림스폰)는 첫 페이지만 읽는다. 링커리어는 약관 제39조 때문에 자동 확인하지 않는다(바로가기만). 새 사이트를 넣을 때는 robots.txt 와 함께 이용약관의 자동 수집 조항도 확인한다. 기자단·서포터즈는 건설·건축·토목·국토·주거·재해/건설안전 관련만.
- 보관 기간: 기본 `max_age_months`(8), 분류별 `max_age_months_by_group`, 대상별 `max_age_months`(가장 우선. 해외 › 유학장학 대상은 12, 해마다 한 번 공고라서). 대상별 값은 웹·PC 편집 화면에서 저장해도 유지된다.
- 공지 보기 왼쪽 분류는 config `group_folders` 묶음으로 열고 닫는다. 대상의 분류(group)를 바꾸면 build_site.py 가 예전 글도 새 분류로 보여 준다. 대상 이름을 바꾸면 `renamed_sources`(예전 이름: 새 이름)에 적는다. 소분류는 `sub_rules`(글 제목 키워드, 위 규칙부터 적용)가 있으면 내용별, `flat_groups` 는 소분류 없음, 나머지는 게시판별이다.

## 수정 후 확인 순서
1. `python -c "import crawler, app"` 로 문법 확인.
2. `python app.py` 실행 → 감시 대상 관리 → 바꾼 대상 **미리보기**.
3. 공지 보기 → **지금 확인** → 하단 '감시 대상별 상태'에 오류가 없는지 본다.
