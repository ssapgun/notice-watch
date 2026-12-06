---
trigger: always_on
---

# notice-watch 작업 규칙 (Antigravity 워크스페이스 규칙)

이 저장소는 **Claude Code(클라우드)와 Antigravity(내 노트북)가 번갈아 고친다.** 프로젝트 설명·원칙·파일별 역할은 저장소 맨 위 `AGENTS.md` 에 있다. 이 파일은 그 위에 얹는 **작업 방식** 규칙이다. 둘이 어긋나면 `AGENTS.md` 의 '반드시 지킬 원칙'이 우선한다.

## 1. 시작 전에
0. **`.agents/rules/status.md` 를 먼저 읽는다.** 열린 PR·다음 할 일·일부러 안 한 것·알려진 문제가 있다. 끝낼 때(PR 을 올릴 때) 이 파일도 고친다.
1. `git fetch origin` 후 `origin/main` 최신본에서 새 브랜치를 만든다. 예전 브랜치를 이어 쓰지 않는다.
2. 열려 있는 PR 을 확인한다(GitHub 'Pull requests'). 같은 파일(`config.yaml`, `docs/index.html`, `crawler.py`)을 고치는 PR 이 열려 있으면 **그 PR 이 병합된 뒤에** 시작한다. 두 PR 이 같은 줄을 고치면 충돌한다.
3. 브랜치 이름은 `feat/…`(기능), `fix/…`(버그), `src/…`(감시 대상 추가) 처럼 한눈에 알 수 있게 짓는다. 이미 원격에 있는 이름은 쓰지 않는다(`git ls-remote --heads origin`).

## 2. 고칠 때
- **main 에 직접 푸시하지 않는다.** 브랜치 → 커밋 → 푸시 → PR → 사용자가 "병합"이라고 한 뒤에만 병합한다.
- **봇이 쓰는 파일은 손대지 않는다:** `data/`(notices.db·page_snapshots·gcal_state.json), `docs/data/`(data.json·briefing.json), `docs/calendar.ics`. GitHub Actions 가 6시간마다 커밋한다. 이 파일들이 충돌하면 원격(main) 쪽을 그대로 받는다.
- **비밀값은 어디에도 쓰지 않는다.** `DATA_GO_KR_KEY`·`TELEGRAM_*`·`ANTHROPIC_API_KEY`·`GOOGLE_*` 는 GitHub Secret 에만 있다. 노트북에서 시험할 때는 터미널 환경변수로만 넣고, `.env` 를 만들면 `.gitignore` 에 있는지 먼저 확인한다.
- **공개 저장소다.** 성적·생년월일(월·일)·주소 상세·연락처 같은 개인 정보는 커밋하지 않는다. 내 스펙·성적은 브라우저 저장(localStorage)에만 둔다.
- **새 감시 대상**은 robots.txt 와 **이용약관의 자동 수집 조항**을 둘 다 확인하고, 확인한 날짜와 결과를 `note` 에 적는다. robots.txt 만 확인했으면 "약관 미확인"이라고 적는다.
- **의존성 추가 금지.** `requirements.txt` 5개 밖의 패키지(playwright 포함)가 필요하면 고치기 전에 사용자에게 묻는다.
- 기능을 바꾸면 `AGENTS.md` 의 해당 파일 설명도 같은 PR 에서 고친다. 다음 에이전트(Claude·Gemini·Antigravity)가 그걸 읽고 일한다.

## 3. 올리기 전에 확인
```
python -c "import crawler, app, build_site, benefits, summarize, briefing, calendar_events"
python -m py_compile *.py
```
- `config.yaml` 을 고쳤으면 `python -c "import yaml; yaml.safe_load(open('config.yaml', encoding='utf-8'))"` 로 읽히는지 본다.
- 감시 대상을 넣거나 고쳤으면 `crawler.test_source()` 로 미리보기를 돌려 글이 실제로 읽히는지 본다(요청 사이 2초 대기는 그대로).
- `docs/index.html` 의 `<script>` 를 고쳤으면 스크립트만 뽑아 `node --check` 로 문법을 본다. 같은 함수 안에서 `const`·`let` 이름이 겹치면 페이지 전체가 멈춘다(예전 사고: `renderCal` 의 `past`).
- 화면을 바꿨으면 컴퓨터 폭과 **휴대폰 폭(560px 이하)** 둘 다 본다. 미디어 쿼리 밖에 넣은 규칙이 휴대폰 배치를 덮어쓴 적이 있다(#34 → #36).

## 4. PR 쓰는 법
- 제목: 한국어 한 줄, 무엇이 바뀌는지.
- 본문: **바꾼 것 / 확인한 것 / 확인 못 한 것** 세 칸. 시험하지 않은 것은 시험하지 않았다고 적는다.
- 병합은 squash. 병합 뒤 브랜치는 지운다(Settings → General → 'Automatically delete head branches' 를 켜 두면 자동).

## 5. 병합 뒤
- `status.md` 의 '지금 열린 PR' 에서 병합된 줄을 지우고, 마지막 갱신 날짜·작성자를 고친다(같은 PR 에서 미리 지워 둬도 된다).
- `config.yaml` 이 바뀐 PR 은 병합하면 `crawl.yml` 이 한 번 돈다. 10~20분 뒤 사이트(https://ssapgun.github.io/notice-watch/) 아래 '감시 대상별 상태'에서 바꾼 대상에 오류가 없는지 본다.
- 오류가 나면 같은 이름 브랜치를 다시 쓰지 말고 새 `fix/…` 브랜치로 고친다.
