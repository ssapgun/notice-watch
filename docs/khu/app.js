"use strict";
// 경희대 학생용 비공식 페이지. ../data/data.json 의 '경희대' 분류 공지와 ../curriculum_ae.json 만 읽는다.
// 저장·관심·체크 기록은 이 브라우저(localStorage, khu. 로 시작하는 키)에만 둔다.
const $ = (s, r = document) => r.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"})[c]);
const store = {
  get(k, d) { try { const v = JSON.parse(localStorage.getItem("khu." + k)); return v ?? d; } catch { return d; } },
  set(k, v) { try { localStorage.setItem("khu." + k, JSON.stringify(v)); } catch { toast("이 브라우저가 저장을 막았다"); } },
};
const safeUrl = u => /^https?:\/\//i.test(u || "") ? u : "#";
const today = () => new Intl.DateTimeFormat("en-CA", {timeZone: "Asia/Seoul"}).format(new Date());
const daysTo = d => Math.round((Date.parse(d) - Date.parse(today())) / 864e5);
let toastT; function toast(m) { const t = $("#toast"); t.textContent = m; t.classList.add("on"); clearTimeout(toastT); toastT = setTimeout(() => t.classList.remove("on"), 1800); }

const ICON = {
  notices: "M5 4h14v16H5zM8 8h8M8 12h8M8 16h5", grad: "M2 9l10-5 10 5-10 5zM6 11v5c3 3 9 3 12 0v-5",
  guides: "M6 5h12v16H6zM9 3h6v4H9zM9 12l2 2 4-4", courses: "M3 8h18v12H3zM9 8V4h6v4M3 13h18",
  global: "M12 3a9 9 0 100 18 9 9 0 000-18zM3 12h18M12 3c5 5 5 13 0 18M12 3c-5 5-5 13 0 18", saved: "M6 3h12v18l-6-5-6 5z"};
const VIEWS = [["notices", "전체 공지", "공지"], ["grad", "졸업요건", "졸업"], ["guides", "신청 가이드", "신청"], ["courses", "수업·프로그램", "수업"], ["global", "국제·교환", "국제"], ["saved", "저장한 공지", "저장"]];
const CATS = ["전체", "일반", "학사", "장학", "취창업"];
const TOPICS = {"수강신청": /수강|계절학기/, "장학금": /장학/, "교환학생": /교환학생|해외파견|파견/, "취업·인턴": /채용|취업|인턴|커리어/, "공모전·대회": /공모전|경진대회|대회|해커톤/, "봉사": /봉사|볼런티어/, "근로": /근로|조교/, "졸업": /졸업/, "대학원": /대학원|연계과정/, "특강·프로그램": /특강|프로그램|교육생|세미나/};
// 신청 가이드: 절차를 지어내지 않는다. 제목이 맞는 최신 공식 공지를 찾아 붙이고, 체크 목록은 공통 준비 순서만 둔다.
const GUIDES = [
  ["수강", "수강신청·정정", /수강신청|수강정정/, /계절학기|교류|설명회|테스트/], ["수강", "계절학기", /계절\s?학기/, /교류/], ["수강", "학점교류", /학점교류/],
  ["학적·전공", "복학", /복학/], ["학적·전공", "휴학", /휴학/], ["학적·전공", "재입학", /재입학/, /대학원|합격/], ["학적·전공", "전과", /전과\s/], ["학적·전공", "다전공·부전공", /다전공|부전공/],
  ["장학·등록", "국가장학금", /국가장학금/], ["장학·등록", "국가근로장학", /국가근로/], ["장학·등록", "교내장학금", /교내장학/], ["장학·등록", "외부 재단 장학생", /재단.*장학|장학회|장학재단/], ["장학·등록", "등록금 납부", /등록금.*(납부|고지)|학부.*등록 안내/, /지원사업/],
  ["졸업", "졸업·조기졸업", /졸업/, /졸업생|졸업요건 변경/], ["졸업", "학부-대학원 연계과정", /연계과정/, /조기졸업/],
  ["생활·교환", "파견 교환학생", /파견 교환학생|교환학생.*모집/], ["생활·교환", "예비군", /예비군/], ["생활·교환", "기숙사", /기숙사|생활관|우정원/],
];
const STEPS = ["공지 원문에서 신청 기간과 마감 시각을 확인했다", "신청 대상(학적·캠퍼스·학년)에 해당하는지 확인했다", "제출 서류를 준비했다", "안내된 방법으로 신청했다", "접수 결과를 확인했다"];

let D = null, CUR = null, items = [], byId = new Map(), groups = [];
const S = {seg: "all", cat: "전체", src: "", q: "", page: 0, guide: 0, ctab: "notice", glob: "all"};

function category(it) {
  if (it.source === "학교 공지 - 장학") return "장학";
  if (/^학교 공지 - /.test(it.source)) return "학사";
  if (/채용|취업|인턴|창업|미래인재|커리어/.test(it.title)) return "취창업";
  if (/장학/.test(it.title)) return "장학";
  if (/수강|복학|휴학|전과|재입학|졸업|학점|다전공|부전공|등록금|계절학기|연계과정/.test(it.title)) return "학사";
  return "일반";
}
function prepare() {
  const srcs = new Set(D.sources.filter(s => s.group === "경희대").map(s => s.name));
  const seen = new Map();
  D.items.filter(i => srcs.has(i.source)).sort((a, b) => (b.date || "").localeCompare(a.date || "")).forEach(i => {
    const key = i.title.replace(/[\s\u200b]/g, "");
    const had = seen.get(key);
    // 여러 게시판에 같은 제목이 30일 안에 올라오면 한 줄로 묶는다
    if (had && Math.abs(Date.parse(had.date) - Date.parse(i.date)) < 30 * 864e5) { if (!had.also.includes(i.source) && had.source !== i.source) had.also.push(i.source); return had.alias.push(i.id); }
    const it = {...i, also: [], alias: [], cat: category(i)};
    seen.set(key, it); items.push(it);
  });
  items.forEach(i => { byId.set(i.id, i); i.alias.forEach(a => byId.set(a, i)); });
  groups = [...srcs].filter(n => items.some(i => i.source === n || i.also.includes(n)));
}

// 저장한 공지는 제목·링크를 함께 적어 둔다: 보관 기간이 지나 data.json 에서 빠져도 남는다
const saved = () => store.get("saved", {});
function dday(it) {
  if (!it.deadline) return `<span class="dd none">마감일은 원문 확인</span>`;
  const n = daysTo(it.deadline);
  return n < 0 ? `<span class="dd past">마감 (${esc(it.deadline.slice(5))})</span>` : `<span class="dd">${n ? "D-" + n : "오늘 마감"} · ${esc(it.deadline.slice(5))}까지</span>`;
}
function li(it) {
  const on = !!saved()[it.url], read = store.get("read", []).includes(it.id);
  return `<li><button type="button" class="open${read ? " read" : ""}" data-open="${esc(it.url)}">${dday(it)}<b>${esc(it.title)}</b><span class="meta">${esc(it.source)} · ${esc(it.date)}${it.also?.length ? ` · 외 ${it.also.length}곳 게시` : ""}</span></button>
  <button type="button" class="bm" data-bm="${esc(it.url)}" aria-pressed="${on}" aria-label="저장: ${esc(it.title)}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="${ICON.saved}"/></svg></button></li>`;
}
const listHtml = (a, none) => a.length ? `<ul class="list">${a.map(li).join("")}</ul>` : `<div class="list"><p class="empty">${none}</p></div>`;
const find = url => items.find(i => i.url === url) || saved()[url];
const btns = (arr, key, attr) => arr.map(([v, t]) => `<button type="button" data-${attr}="${esc(v)}" aria-pressed="${v === key}">${esc(t)}</button>`).join("");

// ── 전체 공지
function notices() {
  $("#main").innerHTML = `<h1>공지</h1><p class="lead">흩어진 경희대 공지를 모아 필요한 소식과 마감을 보여 준다.</p>
  <input class="field" id="q" type="search" placeholder="제목·요약 키워드 검색" aria-label="공지 검색" value="${esc(S.q)}">
  <div class="row"><div class="seg" id="seg"></div><label for="src">게시판</label><select class="field" id="src"><option value="">전체 게시판</option>${groups.map(g => `<option${g === S.src ? " selected" : ""}>${esc(g)}</option>`).join("")}</select></div>
  <div class="tabs" id="cats"></div><div id="out"></div>`;
  noticeList();
}
function noticeList() {
  $("#seg").innerHTML = btns([["all", "전체"], ["due", "마감 임박"], ["topic", "관심 주제"]], S.seg, "seg");
  $("#cats").innerHTML = btns(CATS.map(c => [c, c]), S.cat, "cat");
  const my = store.get("topics", []).filter(t => TOPICS[t]), words = S.q.toLowerCase().split(/\s+/).filter(Boolean);
  let a = items.filter(i => (S.cat === "전체" || i.cat === S.cat) && (!S.src || i.source === S.src || i.also.includes(S.src))
    && words.every(w => (i.title + " " + (i.summary || []).join(" ")).toLowerCase().includes(w)));
  if (S.seg === "due") a = a.filter(i => i.deadline && daysTo(i.deadline) >= 0).sort((x, y) => x.deadline.localeCompare(y.deadline));
  if (S.seg === "topic") a = a.filter(i => my.some(t => TOPICS[t].test(i.title)));
  const pages = Math.max(1, Math.ceil(a.length / 10)); S.page = Math.min(S.page, pages - 1);
  const from = S.page * 10, none = S.seg === "topic" && !my.length ? `관심 주제를 아직 고르지 않았다.<br><br><button class="btn main" data-pref>관심 주제 고르기</button>` : "조건에 맞는 공지가 없다.";
  $("#out").innerHTML = listHtml(a.slice(from, from + 10), none) + (a.length > 10 ? `<div class="pager"><button class="btn" data-pg="-1" ${S.page ? "" : "disabled"}>이전</button><span>${from + 1}–${Math.min(from + 10, a.length)} / ${a.length}</span><button class="btn" data-pg="1" ${S.page < pages - 1 ? "" : "disabled"}>다음</button></div>` : "")
    + (S.seg === "due" ? `<p class="note">제목에 마감일이 적힌 공지만 나온다. 나머지는 원문에서 확인할 것.</p>` : "");
}

// ── 졸업요건
const taken = () => {
  const v = store.get("taken", null); if (v) return new Set(v);
  // 처음 한 번은 대시보드 '내 스펙' 수강 과목(같은 브라우저)에서 이름이 같은 전공 과목을 가져온다
  try { const n = s => String(s).replace(/\s|\(.*?\)/g, ""), mine = new Set((JSON.parse(localStorage.getItem("rdCourses")) || []).filter(c => c.transfer || (c.grade && c.grade !== "F")).map(c => n(c.name)));
    return new Set(CUR.courses.filter(c => mine.has(n(c.name))).map(c => c.code)); } catch { return new Set(); }
};
function grad() {
  const o = {mode: "single", etc: "", tr: false, eng: "", sw: "", ...store.get("grad", {})}, T = taken(), R = CUR.rules, N = R[o.mode];
  const sum = k => CUR.courses.filter(c => c.kind === k && T.has(c.code)).reduce((a, c) => a + c.credit, 0);
  const g = {"전공기초": sum("전공기초"), "전공필수": sum("전공필수"), "전공선택": sum("전공선택")}, major = g["전공기초"] + g["전공필수"] + g["전공선택"];
  const bar = (t, v, n, u = "학점") => `<div class="req"><div><b>${t}</b><span>${v} / ${n}${u}</span></div><div class="track"><i style="width:${Math.min(100, v / n * 100)}%"></i></div><span class="meta">${v >= n ? "충족" : `${n - v}${u} 남음`}</span></div>`;
  const engN = o.tr ? R.english.transfer : R.english.normal, th = T.has(R.thesis.code) || T.has(R.thesis.alt);
  const name = c => CUR.courses.find(x => x.code === c)?.name || c, pre = c => (c.prereq || []).map(p => Array.isArray(p) ? p.map(name).join("·") + " 중 1" : name(p)).join(", ");
  $("#main").innerHTML = `<h1>졸업까지, 무엇이 남았을까?</h1><p class="lead">들은 과목을 체크하면 남은 학점을 바로 계산한다.</p>
  <div class="card"><h2>${esc(CUR.dept)} · ${CUR.year}학년도 교육과정</h2><div class="opts" id="gopt">
    <label>전공 이수 방식<select class="field" data-g="mode">${[["single", "단일전공"], ["double", "다전공"], ["minor", "부전공"]].map(([v, t]) => `<option value="${v}"${v === o.mode ? " selected" : ""}>${t}</option>`).join("")}</select></label>
    <label>교양·기타 이수학점<input class="field" type="number" min="0" max="200" data-g="etc" value="${esc(o.etc)}" placeholder="0"></label>
    <label>영어강의 전공 과목 수<input class="field" type="number" min="0" max="20" data-g="eng" value="${esc(o.eng)}" placeholder="0"></label>
    ${o.tr ? "" : `<label>SW교양·코딩 학점<input class="field" type="number" min="0" max="30" data-g="sw" value="${esc(o.sw)}" placeholder="0"></label>`}
    <label class="ck"><input type="checkbox" data-g="tr"${o.tr ? " checked" : ""}><span>편입생<small>영어강의 ${R.english.transfer}과목, SW 이수 제외</small></span></label></div></div>
  <div class="card"><h2>남은 요건</h2><div class="reqs">${bar("총 이수학점", major + (+o.etc || 0), R.total)}${o.mode === "minor" ? "" : bar("전공기초", g["전공기초"], N["전공기초"])}${bar("전공필수", g["전공필수"], N["전공필수"])}${bar("전공선택", g["전공선택"], N["전공선택"])}${bar("전공 합계", major, N["전공계"])}${bar("영어강의", +o.eng || 0, engN, "과목")}${o.tr ? "" : bar("SW교양·코딩", +o.sw || 0, R.sw.credits)}<div class="req"><div><b>졸업논문</b><span>${th ? "충족" : "남음"}</span></div><span class="meta">건축공학응용설계를 이수해도 인정된다</span></div></div></div>
  <div class="card"><h2>내 이수 과목</h2><div class="years">${[1, 2, 3, 4].map(y => `<div><h3>${y}학년</h3>${CUR.courses.filter(c => c.year === y).map(c => `<label class="ck"><input type="checkbox" data-code="${esc(c.code)}"${T.has(c.code) ? " checked" : ""}><span>${esc(c.name)}<small>${esc(c.kind)} · ${c.credit}학점${pre(c) ? " · 선수 " + esc(pre(c)) : ""}</small></span></label>`).join("")}</div>`).join("")}</div>
  <p class="note">근거: ${esc(CUR.source)} (확인일 ${esc(CUR.checked)}). 지금은 이 학과·학년도만 계산한다. 공식 판정은 학교 졸업사정이 한다. 기록은 이 브라우저에만 저장된다.</p></div>`;
}

// ── 신청 가이드
const guideHits = g => items.filter(i => g[2].test(i.title) && !(g[3] && g[3].test(i.title))).slice(0, 5);
function guides() {
  const g = GUIDES[S.guide], hits = guideHits(g), done = store.get("steps", {})[g[1]] || [], ex = (hits[0]?.summary || []).slice(0, 4);
  $("#main").innerHTML = `<h1>신청 준비, 순서대로.</h1><p class="lead">신청 종류를 고르면 가장 최근 공식 공지와 준비 순서를 보여 준다.</p><div class="two">
  <div class="menu">${[...new Set(GUIDES.map(x => x[0]))].map(k => `<h3>${k}</h3>` + GUIDES.map((x, n) => x[0] === k ? `<button type="button" data-guide="${n}" aria-pressed="${n === S.guide}">${x[1]}</button>` : "").join("")).join("")}</div>
  <div class="card" id="gcard"><h2>${g[1]}</h2>${hits[0] ? `<div class="quote"><b>${esc(hits[0].title)}</b><p class="meta">${esc(hits[0].source)} · ${esc(hits[0].date)}</p>${ex.map(x => `<p>${esc(x)}</p>`).join("")}</div><a class="btn main" href="${esc(safeUrl(hits[0].url))}" target="_blank" rel="noopener">공식 원문 열기</a>` : ""}
  <h3>준비 순서</h3><ol class="steps">${STEPS.map((s, n) => `<li><label><input type="checkbox" data-step="${n}"${done.includes(n) ? " checked" : ""}>${s}</label></li>`).join("")}</ol>
  <h3>관련 공지</h3>${listHtml(hits, "최근 수집한 공지에 이 신청 안내가 없다. 학교 홈페이지에서 확인할 것.")}</div></div>`;
}

// ── 수업·프로그램
function courses() {
  const prog = items.filter(i => /모집|특강|프로그램|교육생|참가자|참여자/.test(i.title) && !/장학|신입생 모집/.test(i.title)).slice(0, 30);
  $("#main").innerHTML = `<h1>궁금한 수업, 한눈에.</h1><p class="lead">모집 중인 프로그램과 학과 전공 수업을 살펴본다.</p><div class="seg" style="margin-bottom:16px">${btns([["notice", "모집·프로그램"], ["course", "전공 수업"]], S.ctab, "ctab")}</div>
  ${S.ctab === "notice" ? listHtml(prog, "모집 공지가 없다.") : `<div class="card"><h2>${esc(CUR.dept)} 전공 ${CUR.courses.length}과목</h2><div class="tw"><table><thead><tr><th>학년</th><th>과목</th><th>구분</th><th>학점</th><th>개설 학기</th></tr></thead><tbody>${[...CUR.courses].sort((a, b) => a.year - b.year).map(c => `<tr><td>${c.year}</td><td><b>${esc(c.name)}</b></td><td>${esc(c.kind)}</td><td>${c.credit}</td><td>${c.sem.length ? c.sem.join("·") + "학기" : "책자 확인"}</td></tr>`).join("")}</tbody></table></div><p class="note">근거: ${esc(CUR.source)}. 실제 개설 여부는 수강신청 시스템에서 확인할 것.</p></div>`}`;
}

// ── 국제·교환
function global() {
  const F = {all: i => /국제처/.test(i.source) || /유학생|외국인|교환학생/.test(i.title), out: i => /해외파견/.test(i.source) || /교환학생|해외파견/.test(i.title), foreign: i => /유학생|외국인|한국어/.test(i.title), lang: i => /토플|TOEFL|토익|어학/i.test(i.title)};
  $("#main").innerHTML = `<h1>캠퍼스 밖으로, 한 걸음.</h1><p class="lead">교환·파견, 외국인 유학생, 어학 공지를 모았다.</p><div class="tabs">${btns([["all", "전체"], ["out", "교환·파견"], ["foreign", "외국인 유학생"], ["lang", "어학"]], S.glob, "glob")}</div>${listHtml(items.filter(F[S.glob]).slice(0, 40), "해당하는 공지가 없다.")}`;
}
function savedView() {
  $("#main").innerHTML = `<h1>저장한 공지</h1><p class="lead">이 브라우저에만 저장된다.</p>${listHtml(Object.values(saved()).sort((a, b) => (b.date || "").localeCompare(a.date || "")), "저장한 공지가 없다. 공지 오른쪽 책갈피를 누르면 여기에 모인다.")}`;
}

const RENDER = {notices, grad, guides, courses, global, saved: savedView};
const viewNow = () => RENDER[location.hash.slice(1)] ? location.hash.slice(1) : "notices";
function render() {
  const v = viewNow(), cur = k => k === v ? ' aria-current="page"' : "";
  $("#topnav").innerHTML = VIEWS.map(([k, t]) => `<a href="#${k}"${cur(k)}>${t}</a>`).join("");
  $("#botnav").innerHTML = VIEWS.map(([k, , t]) => `<a href="#${k}"${cur(k)}><svg viewBox="0 0 24 24" aria-hidden="true"><path d="${ICON[k]}"/></svg>${t}</a>`).join("");
  document.title = "KHU INSIDE · " + VIEWS.find(x => x[0] === v)[1];
  if ((v === "grad" || v === "courses") && !CUR) { $("#main").innerHTML = `<p class="empty">교육과정 자료를 불러오지 못했다. 새로고침할 것.</p>`; return; }
  RENDER[v]();
}
// 다시 그린 뒤 누르던 단추로 초점을 돌려 준다(키보드 사용)
function redraw(fn, sel) { fn(); sel && $(sel)?.focus({preventScroll: true}); }

function openItem(url) {
  const i = find(url); if (!i) return;
  const r = store.get("read", []); if (!r.includes(i.id)) store.set("read", [...r, i.id].slice(-2000));
  const sm = (i.summary || []).slice(0, 6);
  $("#dlgBody").innerHTML = `${dday(i)}<h2 id="dlgTitle">${esc(i.title)}</h2><p class="meta">${esc([i.source, ...(i.also || [])].join(", "))} · ${esc(i.date)}</p>
  ${sm.length ? `<div class="quote">${sm.map(x => `<p>${esc(x)}</p>`).join("")}</div>` : `<p class="note">요약이 없는 공지다. 원문에서 확인할 것.</p>`}
  <div class="acts"><a class="btn main" href="${esc(safeUrl(i.url))}" target="_blank" rel="noopener">공식 원문 열기</a><button type="button" class="btn" data-close>닫기</button></div>`;
  document.querySelectorAll("[data-open]").forEach(b => b.dataset.open === url && b.classList.add("read"));
  $("#dlg").showModal();
}
function pref() {
  const my = store.get("topics", []);
  $("#dlgBody").innerHTML = `<h2 id="dlgTitle">관심 주제</h2><p class="note">고른 주제의 공지가 '관심 주제'에 모인다. 이 브라우저에만 저장된다.</p><div class="chips" style="margin-top:14px">${Object.keys(TOPICS).map(t => `<label><input type="checkbox" data-topic="${t}"${my.includes(t) ? " checked" : ""}>${t}</label>`).join("")}</div>
  <div class="acts"><button type="button" class="btn main" data-topicgo>관심 공지 보기</button><button type="button" class="btn" data-close>닫기</button></div>`;
  $("#dlg").showModal();
}

document.addEventListener("click", e => {
  if (e.target === $("#dlg")) return $("#dlg").close();
  const b = e.target.closest("button"); if (!b) return; const d = b.dataset;
  if (b.id === "openPref" || "pref" in d) return pref();
  if ("close" in d) return $("#dlg").close();
  if ("topicgo" in d) { S.seg = "topic"; S.page = 0; $("#dlg").close(); if (viewNow() === "notices") noticeList(); else location.hash = "notices"; return; }
  if (d.open) return openItem(d.open);
  if (d.bm) {
    const s = saved(), i = find(d.bm); if (!i) return;
    if (s[d.bm]) delete s[d.bm]; else s[d.bm] = {id: i.id, title: i.title, url: i.url, source: i.source, date: i.date, deadline: i.deadline, summary: i.summary, also: i.also};
    store.set("saved", s); b.setAttribute("aria-pressed", !!s[d.bm]); toast(s[d.bm] ? "저장했다" : "저장을 취소했다"); if (viewNow() === "saved") savedView(); return;
  }
  if (d.seg) { S.seg = d.seg; S.page = 0; return redraw(noticeList, `[data-seg="${d.seg}"]`); }
  if (d.cat) { S.cat = d.cat; S.page = 0; return redraw(noticeList, `[data-cat="${d.cat}"]`); }
  if (d.pg) { S.page += +d.pg; noticeList(); return $("#cats").scrollIntoView({block: "center"}); }
  if (d.guide) { S.guide = +d.guide; redraw(guides, `[data-guide="${d.guide}"]`); if (innerWidth <= 640) $("#gcard").scrollIntoView(); return; }
  if (d.ctab) { S.ctab = d.ctab; return redraw(courses, `[data-ctab="${d.ctab}"]`); }
  if (d.glob) { S.glob = d.glob; return redraw(global, `[data-glob="${d.glob}"]`); }
});
document.addEventListener("input", e => { if (e.target.id === "q") { S.q = e.target.value; S.page = 0; noticeList(); } });
document.addEventListener("change", e => {
  const el = e.target, d = el.dataset;
  if (el.id === "src") { S.src = el.value; S.page = 0; noticeList(); }
  if (d.g) { store.set("grad", {...store.get("grad", {}), [d.g]: el.type === "checkbox" ? el.checked : el.value}); redraw(grad, `[data-g="${d.g}"]`); }
  if (d.code) { const t = taken(); el.checked ? t.add(d.code) : t.delete(d.code); store.set("taken", [...t]); redraw(grad, `[data-code="${d.code}"]`); }
  if (d.step) { const a = store.get("steps", {}), k = GUIDES[S.guide][1], s = new Set(a[k] || []); el.checked ? s.add(+d.step) : s.delete(+d.step); a[k] = [...s]; store.set("steps", a); }
  if (d.topic) { const s = new Set(store.get("topics", [])); el.checked ? s.add(d.topic) : s.delete(d.topic); store.set("topics", [...s]); if (viewNow() === "notices") noticeList(); }
});
addEventListener("hashchange", () => { if (location.hash === "#main") return; render(); scrollTo(0, 0); });

// 학교 마크: logo.png 가 있으면 그것을, 없으면 글자 표식을 쓴다
const im = new Image(); im.alt = ""; im.onload = () => { const m = $("#mark"); m.replaceChildren(im); m.classList.add("img"); }; im.src = "logo.png";

(async () => {
  const get = async u => { const r = await fetch(u, {cache: "no-cache"}); if (!r.ok) throw new Error(r.status); return r.json(); };
  const [a, b] = await Promise.allSettled([get("../data/data.json"), get("../curriculum_ae.json")]);
  if (a.status === "rejected") { $("#main").innerHTML = `<p class="empty">공지를 불러오지 못했다. 잠시 뒤 새로고침할 것.</p>`; return; }
  D = a.value; CUR = b.status === "fulfilled" ? b.value : null;
  prepare(); $("#stamp").textContent = `최근 반영 ${D.generated_at.slice(0, 16)}.`; render();
})();
