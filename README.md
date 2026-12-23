# 공지·입시 감시 대시보드

> **웹 버전**(PC를 켜 두지 않아도 되고 휴대폰에서도 보는 방식)은 `WEB_SETUP.md` 를 따라 설정한다.
> 아래는 내 PC에서 돌리는 방식(app.py)이다. 둘 다 같은 config.yaml 을 쓴다.

학교 공지와 국내외 대학원 입시 페이지를 한 화면에서 보는 로컬 웹 대시보드.

## 설치 (최초 1회)
압축을 푼 폴더에서:
```
pip install requests beautifulsoup4 pyyaml openpyxl
```

## 실행
```
python app.py
```
또는 Windows 에서 `실행.bat` 더블클릭.
브라우저가 http://127.0.0.1:8765 를 자동으로 연다. 창을 닫아도 서버는 켜져 있고, 터미널에서 Ctrl+C 로 끈다.

KHU INSIDE(경희대 공지·졸업요건 화면, 내 PC 전용)는 `KHU 실행.bat` 을 더블클릭하거나 `python khu.py` 로 연다. 주소는 http://127.0.0.1:8766.

- **지금 확인**: 등록된 모든 대상을 바로 확인한다 (약 1분, 사이트당 2초 간격).
- **자동 확인**: 켜 둔 동안 `config.yaml`의 `auto_check_hours`(기본 6시간)마다 스스로 확인한다.
- **처음 확인**: 지금 올라와 있는 글은 '읽음'으로 쌓인다. 그 뒤 새로 올라온 글에만 빨간 삼각형이 붙는다.
- **페이지 변경 감지** 대상(교토대·도호쿠대·독일 등)은 첫 확인 때 기준만 저장하고, 다음 확인부터 새로 생긴 문장을 보여준다.
- **공지 정리 보기**: 새 글은 상세 페이지를 한 번 읽어 정리해 둔다. 맨 끝에는 항상 원문 링크가 붙는다. 첨부파일은 읽지 않는다.
  - `ANTHROPIC_API_KEY` 환경변수가 있으면 Claude 가 항목별로 정리하고 외국어 글은 한국어로 번역한다. 없으면 본문 앞부분 발췌만 한다.
  - Windows: `setx ANTHROPIC_API_KEY "sk-ant-..."` 실행 후 터미널을 새로 열고 `python app.py`. 키 발급과 비용은 WEB_SETUP.md 7번.
- 제목을 누르면 원문이 새 탭으로 열리고 읽음 처리된다. ☆로 별표, 왼쪽 아래에서 엑셀로 내보내기.

## 막힌 사이트 제목 자동 올리기 (웹 버전, 개인 노트북)
GitHub 서버에서 접속이 막히는 대상(`config.yaml` 의 `web_skip`: 건설기술교육원, 대한토목학회 2곳, DAAD, SK하이닉스 뉴스룸)은 내 노트북에서 읽어 제목만 올린다.
- 등록 (매일 08:30·20:30, 꺼져 있어 놓친 실행은 켜질 때 한 번): **집의 개인 노트북**에서 집 와이파이에 연결하고, 이 폴더에서 PowerShell 을 열어
  `powershell -ExecutionPolicy Bypass -File .\local_sync_register.ps1`
  컴퓨터 이름·사용자·와이파이 이름이 나온다. 맞으면 `집` 을 입력한다. 이 정보가 `local_sync.allow`(이 PC에만, 커밋 안 됨)에 저장된다.
- 실행: `local_sync.bat`. 등록한 PC·와이파이가 아니면 아무것도 하지 않는다(부트캠프 노트북·기관 와이파이 차단). 맞으면 최신본을 받고 → `local_titles.py` 로 제목을 읽고 → 바뀐 것이 있을 때만 `config.yaml` 을 커밋·푸시한다. 기록은 `local_sync.log`.
- 해제: `Unregister-ScheduledTask -TaskName notice-watch-local-titles -Confirm:$false`
- 조건: 이 폴더가 GitHub 저장소를 `git clone` 한 것이고, main 브랜치이고, 이 PC에서 `git push` 가 되어야 한다(처음 한 번 로그인).
- **부트캠프 노트북에서는 등록하지 말 것.** 등록하지 않은 PC에서는 `local_sync.bat` 을 눌러도 돌지 않는다. 집 와이파이가 아닌 곳(기관·카페)에서도 돌지 않는다. 와이파이 이름이 바뀌면 다시 등록한다.
- `config.yaml` 에 커밋하지 않은 수정이 있으면 건너뛴다(덮어쓰지 않게). 푸시하면 공지 확인이 한 번 돌아 몇 분 뒤 사이트에 나온다.

## 폴더 구성
```
app.py            웹 대시보드 서버
crawler.py        크롤링 엔진 (python crawler.py 로 화면 없이도 실행 가능)
summarize.py      공지 정리·번역 (상세 페이지 본문 → 한국어 요약)
notify.py         텔레그램 알림 (토큰이 있을 때만)
calendar_events.py 일정 (사이트 '일정' 탭, docs/calendar.ics, 일정 미리 알림)
briefing.py       아침 브리핑 (매일 06:40, 사이트 '브리핑' 탭 + 텔레그램). 지역·뉴스 분야는 briefing.yaml 에서 고친다
                  시험: python briefing.py --no-telegram
config.yaml       감시 대상 목록
static/index.html 대시보드 화면
notices.db        수집 결과 (자동 생성)
page_snapshots/   페이지 변경 감지용 사본 (자동 생성)
```
처음부터 다시 받고 싶으면 `notices.db`와 `page_snapshots/`를 지운다.

## 감시 대상 추가·수정·삭제
대시보드 위쪽 **감시 대상 관리** 탭에서 한다. 서버를 다시 켤 필요 없이 다음 확인부터 반영된다.

- **켜기/끄기**: 스위치. 잠시 쉬게 할 때는 삭제보다 이쪽이 낫다.
- **새 대상 추가** 순서
  1. 이름, 분류, 주소를 넣는다. 메모에 넣은 이유를 적어 둔다.
  2. 방식을 고른다.
     - 게시판: 글 목록이 있는 페이지. **구조 자동 추정**을 누르면 글 한 줄·제목 링크를 찾아 채우고 바로 미리보기를 보여준다.
     - 페이지 변경 감지: 게시판이 없는 안내 페이지. **미리보기**로 본문이 잘 잡히는지만 본다.
  3. 미리보기에서 제목·날짜·링크가 맞으면 **저장**.
- **수정**: 이름을 바꿔도 그동안 모은 글은 새 이름으로 이어진다.
- **삭제**: '그동안 모은 글도 지운다'를 체크하면 목록에서도 사라진다.
- **↑ ↓**: 같은 화면에서 보이는 순서.
- **제외한 곳 메모**: 뺀 곳과 이유를 적어 두는 칸.
- robots.txt가 수집을 금지한 사이트는 미리보기 단계에서 막힌다.
- 저장할 때마다 바로 이전 설정이 `config.yaml.bak`에 남는다. 잘못 지웠으면 이 파일 이름을 `config.yaml`로 바꾸면 된다.

## config.yaml 항목 (직접 고칠 때만 참고)
| 항목 | 뜻 |
|---|---|
| type | board(게시판) / watch(페이지 변경 감지) |
| list_url / url | 게시판 목록 주소({page} = 페이지 번호) / 감시할 페이지 주소 |
| row_selector, title_selector | 글 한 줄, 그 안의 제목 링크 (CSS 선택자) |
| title_text_selector, date_selector, remove_in_title | 링크 안 제목 부분, 날짜 칸, 제목에서 지울 꼬리표 |
| category_selector, categories | 말머리 칸과 수집할 말머리 |
| link_regex, link_template | 링크가 javascript:view('123') 형태일 때 상세 주소 만드는 규칙 |
| include, exclude | 제목 키워드 필터 |
| detail_selector | 글 상세 페이지의 본문 칸 (정리할 때 읽는 부분) |
| content_selector, keywords | (watch) 본문 영역, 이 단어가 든 변경만 알림 |
| enabled, note | 켜짐 여부, 메모 |
| max_age_months, max_pages (맨 위 단계) | 이 개월 수(기본 8)보다 오래된 글은 모으지도 보여주지도 않는다. 그 기간 글을 빠짐없이 모으려고 게시판 페이지를 max_pages(기본 25)까지 넘긴다 |
| max_age_months_by_group | 분류별 보관 기간 (예: 경희대: 3). 없는 분류는 max_age_months |
| page_size | 주소에 {offset}(글 순번)을 쓰는 게시판의 한 페이지 글 수 |
| highlight (맨 위 단계) | keywords: 화면에서 노란 표시·'관심 키워드 글만' / exclude: 오탐 제외어 / alert: 텔레그램 알림 키워드 |
| exams (맨 위 단계) | 날짜가 아직 없는 시험·공모전·방학 프로그램 카드: status(상시/미발표/미정)와 note. 날짜가 정해진 일정은 schedule.json(웹 '일정' 탭·구글 캘린더에서 고침) |
| academic_calendar | sources(학사 게시판)와 keywords(복학·수강신청 등): 이 공지들의 본문에서 기간을 뽑아 일정 탭과 calendar.ics 에 넣는다 |
| calendar_alert_days | 일정 종류별 텔레그램 미리 알림 날짜 (기본: 접수 마감 3일 전·당일, 시험 7일 전·1일 전) |
| links (맨 위 단계) | 자동 확인하지 않고 화면 왼쪽에 바로가기로만 두는 곳 (robots.txt·이용약관상 수집 불가한 사이트) |

## 지키는 원칙
매번 robots.txt 확인, 요청 간 2초 대기, 크롤러임을 밝히는 User-Agent, 로그인·우회·비공개 API 호출 없음, 개인 용도로만 사용.
서버는 내 PC(127.0.0.1)에서만 열린다.
