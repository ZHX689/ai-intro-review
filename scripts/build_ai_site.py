# -*- coding: utf-8 -*-
"""Build the 人工智能导论 practice website from the six CSV banks listed in
人工智能导论_作业题库总览.md. Source content is not rewritten except layout/parser
normalisation; platform answers remain authoritative.
"""
import csv
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT.parent
OUT = ROOT / "site"
DATA = ROOT / "data"
OUT.mkdir(parents=True, exist_ok=True)
DATA.mkdir(parents=True, exist_ok=True)

BANKS = [
    "第二章线上课作业",
    "机器学习作业",
    "生成式判别式智能体与具身智能",
    "提示词工程课后作业",
    "神经网络",
    "第六章作业-计算机视觉",
]
LETTERS = "ABCD"


def parse_blanks(answer: str):
    """Turn platform fill answers like '(1) 计算;运算；(2) 存储;储存' into
    [[alt, ...], [alt, ...]]. A single blank may use ;/； as alternatives."""
    answer = (answer or "").strip()
    parts = re.split(r"[\(（]\s*\d+\s*[\)）]\s*", answer)
    if len(parts) >= 2 and parts[0].strip() == "":
        chunks = [p for p in parts[1:] if p.strip()]
    else:
        chunks = [answer]
    out = []
    for chunk in chunks:
        chunk = chunk.strip().strip("；;")
        alts = []
        for alt in re.split(r"[;；]", chunk):
            alt = alt.strip()
            if not alt:
                continue
            if alt not in alts:
                alts.append(alt)
            # accept the short form inside parentheses, e.g. 标签（Label） -> 标签
            short = re.sub(r"[（(][^（()）]*[）)]\s*$", "", alt).strip()
            if short and short != alt and short not in alts:
                alts.append(short)
        if alts:
            out.append(alts)
    return out or [[answer]]


def load_bank():
    questions = []
    chapters = []
    for bi, name in enumerate(BANKS, 1):
        path = SRC / f"{name}_作业题库.csv"
        rows = list(csv.DictReader(path.open(encoding="utf-8-sig", newline="")))
        assert rows, path
        for r in rows:
            qtype = r["题型"].strip()
            no = int(r["题号"])
            opts = []
            for L in LETTERS:
                v = (r.get("选项" + L) or "").strip()
                if v:
                    opts.append(v)
            if qtype == "判断题" and not opts:
                opts = ["对", "错"]
            answer = (r.get("正确答案") or "").strip()
            q = {
                "id": f"A{bi}-{no}",
                "part": name,
                "code": f"A{bi}",
                "no": no,
                "type": qtype,
                "stem": (r.get("题干") or "").strip(),
                "options": opts,
                "answer": answer,
                "score": float(r.get("本题得分") or 0),
                "my": (r.get("平台我的作答") or "").strip(),
                "ok": (r.get("是否答对") or "").strip() == "是",
                "explain": (r.get("解析") or "").strip() or "平台未提供解析。",
                "teacher": (r.get("教师批语") or "").strip(),
                "kp": (r.get("知识点") or "").strip() or name,
                "exam": qtype != "简答题",
            }
            if qtype == "填空题":
                q["blanks"] = parse_blanks(answer)
            else:
                q["blanks"] = []
            questions.append(q)
        chapters.append({"name": name, "code": f"A{bi}", "count": len(rows)})
    return questions, chapters


def replace_function(src, name, new):
    pat = re.compile(r"function\s+" + re.escape(name) + r"\s*\([^)]*\)\s*\{.*?^\}", re.M | re.S)
    m = pat.search(src)
    assert m, f"function not found: {name}"
    return src[:m.start()] + new.strip() + src[m.end():]


def replace_once(src, old, new):
    assert src.count(old) == 1, (src.count(old), old[:120])
    return src.replace(old, new)


def build_html(questions, chapters):
    template = (ROOT / "scripts" / "template.html").read_text(encoding="utf-8")
    s = template
    bank_json = json.dumps(questions, ensure_ascii=False, separators=(",", ":"))
    s = re.sub(r"^const BANK = \[.*?\];$", lambda m: "const BANK = " + bank_json + ";", s, count=1, flags=re.M)
    s = replace_once(s, "const KP_HINTS = {};", "const KP_HINTS = " + json.dumps({c["name"]: "按本题作业与题干关键词回看教材，重点复习失分题的易混概念。" for c in chapters}, ensure_ascii=False) + ";")
    s = replace_once(s, "const KP_DETAIL = {};", "const KP_DETAIL = {};")
    s = replace_once(s, 'const TYPE_KEYS = ["多选题", "单选题", "判断题"];', 'const TYPE_KEYS = ["单选题", "多选题", "判断题", "填空题"];')
    s = replace_once(s, 'const TYPE_LABELS = { "多选题": "多项选择题", "单选题": "单项选择题", "判断题": "判断题" };', 'const TYPE_LABELS = { "单选题": "单项选择题", "多选题": "多项选择题", "判断题": "判断题", "填空题": "填空题", "简答题": "简答题（参考）" };')
    s = replace_once(s, "const TYPE_RATIO = [0.4, 0.4, 0.2];", "const TYPE_RATIO = [0.4, 0.3, 0.2, 0.1];")
    s = re.sub(r"^const PART_ORDER = \[.*?\];$", "const PART_ORDER = " + json.dumps([c["name"] for c in chapters], ensure_ascii=False) + ";", s, count=1, flags=re.M)
    s = replace_once(s, 'const WRONG_KEY = "c_language_bank_v1_wrong_v1";', 'const WRONG_KEY = "ai_intro_wrong_v1";')
    s = replace_once(s, 'const RECENT_KEY = "c_language_bank_v1_recent_v1";', 'const RECENT_KEY = "ai_intro_recent_v1";')
    s = replace_once(s, "const RECENT_LIMIT = 68;", "const RECENT_LIMIT = 223;")

    # ---- markup ----
    for old, new in [
        ("<title>C 语言题库 · 模拟考试</title>", "<title>人工智能导论题库 · 作业刷题</title>"),
        ('<div class="brand-mark">C</div>', '<div class="brand-mark">AI</div>'),
        ('<div><b>C 语言</b><small>C 语言 · 刷题与模拟考试</small></div>', '<div><b>人工智能导论</b><small>人工智能导论 · 作业刷题</small></div>'),
        ("C LANGUAGE · PRACTICE", "INTRODUCTION TO AI · PRACTICE"),
        ("<h1>模拟<em>考试</em></h1>", "<h1>作业<em>刷题</em></h1>"),
        ("按考试规模从课程题库随机组卷。交卷后自动评分，逐题给出答案，并汇总错题与薄弱知识点。", "按作业与题型从课程题库随机组卷。交卷后自动评分，逐题给出答案与解析，错题自动收录并可重练。"),
        ('<span><b id="bankTotal">68</b> 道题库</span>', '<span><b id="bankTotal">223</b> 道题库</span>'),
        ('<span><b>12</b> 个章节</span>', '<span><b id="partCount">6</b> 个作业</span>'),
        ('<span><b>3</b> 种题型</span>', '<span><b id="typeCount">5</b> 种题型</span>'),
        ('<span>多选题 <b>13</b> · 单选题 <b>54</b> · 判断题 <b>1</b></span>', '<span id="typeStats">单选题 99 · 多选题 65 · 判断题 34 · 填空题 24 · 简答题 1</span>'),
        ('<span id="poolInfo">全库 68 题</span>', '<span id="poolInfo">全库 222 题可考</span>'),
        ('<button class="preset" data-total="20">随堂小测 · 20题</button>', '<button class="preset" data-total="20">随堂小测 · 20题</button>'),
        ('<button class="preset" data-total="30">阶段练习 · 30题</button>', '<button class="preset" data-total="30">阶段练习 · 30题</button>'),
        ('<button class="preset active" data-total="50">标准卷 · 50题</button>', '<button class="preset active" data-total="50">标准卷 · 50题</button>'),
        ('<button class="preset" data-total="68">全库模考 · 68题</button>', '<button class="preset" data-total="222">全库刷题 · 222题</button>'),
        ('<input type="range" id="totalRange" min="10" max="68" step="1" value="50">', '<input type="range" id="totalRange" min="5" max="222" step="1" value="50">'),
        ('<div class="range-labels"><span>10 题</span><span id="totalBig">50 题</span><span id="rangeMax">68 题</span></div>', '<div class="range-labels"><span>5 题</span><span id="totalBig">50 题</span><span id="rangeMax">222 题</span></div>'),
        ('<p class="hint" id="startHint">标准卷为多选 20、单选 20、判断 10；交卷后显示分数、逐题答案与逐项解析。</p>', '<p class="hint" id="startHint">优先抽未做过的题；交卷后显示分数、逐题答案与解析。</p>'),
        ('<p class="bank-desc">答错的题会自动收录。可查看、移除错题，或直接按错题库重新组卷。</p>', '<p class="bank-desc">答错的题会自动收录。可查看、移除错题，按错题库重练，或直接刷平台失分题。</p>'),
        ('<button class="btn gold" id="btnWrongStart" disabled>错题重练</button>', '<button class="btn gold" id="btnWrongStart" disabled>错题重练</button>\n          <button class="btn ghost" id="btnPlatformWrong">平台失分题</button>\n          <button class="btn ghost" id="btnShortRef">简答题参考</button>'),
        ('<p class="foot">题库依据 C 语言单选题、多选题整理 · 共 68 题 · 每题 2 分</p>', '<p class="foot">题库依据《人工智能导论》6 份作业整理 · 共 223 题（222 道自动判分 + 1 道简答参考）</p>'),
    ]:
        s = replace_once(s, old, new)

    # CSS additions for fill inputs and short reference
    css_add = '''
.fill-wrap{display:flex;flex-direction:column;gap:10px;margin-top:4px}
.fill-tip{font-size:12.5px;color:#697386}
.fill-row{display:flex;align-items:center;gap:12px;background:#f6f0e4;border:1px solid #e3d6b8;border-radius:12px;padding:10px 14px}
.fill-no{font-size:12px;color:#8a6a2c;font-weight:700;white-space:nowrap}
.fill-input{flex:1;width:100%;border:0;background:transparent;outline:none;font-size:15px;color:#172132;padding:4px 0}
.fill-row:focus-within{border-color:#b98a2e;box-shadow:0 0 0 3px rgba(216,180,106,.16)}
.short-ref-list{display:flex;flex-direction:column;gap:12px;margin-bottom:14px}
.short-ref{border:1px solid var(--line);border-radius:14px;padding:16px;background:rgba(255,255,255,.03)}
.short-ref .review-head{margin-bottom:8px}
.short-block{margin-top:12px;padding:12px 14px;border-radius:10px;background:rgba(255,255,255,.035);border-left:2px solid var(--gold)}
.short-block b{display:block;margin-bottom:6px;color:#f0d69a;font-size:12.5px;letter-spacing:.08em}
.short-block p{margin:0;white-space:pre-wrap;line-height:1.8;font-size:13.5px;color:#dbe3ef}
'''
    s = replace_once(s, "</style>", css_add + "</style>")

    short_modal = '''
<div class="modal" id="shortModal" aria-hidden="true">
  <div class="modal-card">
    <div class="modal-head"><h2>简答题参考</h2><button class="modal-close" id="closeShort" aria-label="关闭">×</button></div>
    <div class="short-ref-list" id="shortRefList"></div>
    <p class="hint">简答题为主观题，不参与自动评分；请对照平台参考答案与教师批语自评。</p>
  </div>
</div>
'''
    s = replace_once(s, "<script>", short_modal + "<script>")

    # ---- JS helpers ----
    helper = '''
function formatNum(n) { return Number.isInteger(n) ? String(n) : String(Math.round(n * 100) / 100); }
function normText(s) {
  return String(s == null ? "" : s).toLowerCase()
    .replace(/\\s+/g, "")
    .replace(/[，。．；;：:（）()“”"'‘’、\\-—_《》〈〉【】\\[\\]\\.]/g, "");
}
function fillCorrectCount(q, sel) {
  const arr = Array.isArray(sel) ? sel : [];
  return (q.blanks || []).filter((alts, i) => alts.some(a => normText(a) === normText(arr[i] || ""))).length;
}
function hasAnswer(q) {
  const a = state.answers[q.id];
  if (q.type === "填空题") return Array.isArray(a) && a.some(v => String(v || "").trim());
  return Array.isArray(a) ? a.length > 0 : !!(a && String(a).trim());
}
function updateAnsweredCount() {
  const answered = state.paper.filter(x => hasAnswer(x)).length;
  $("#answeredCount").textContent = `已答 ${answered} / ${state.paper.length}`;
}
'''
    s = replace_once(s, "const $ = (sel, root = document) => root.querySelector(sel);", helper + "\nconst $ = (sel, root = document) => root.querySelector(sel);")

    s = replace_function(s, "poolFor", '''
function poolFor(parts) {
  return BANK.filter(q => parts.includes(q.part) && q.exam !== false);
}
''')

    s = replace_function(s, "updateSetup", '''
function updateSetup() {
  const parts = selectedParts();
  const pool = poolFor(parts);
  const avail = {};
  TYPE_KEYS.forEach(k => avail[k] = pool.filter(q => q.type === k).length);
  const max = Math.max(0, pool.length);
  const range = $("#totalRange");
  range.max = Math.max(5, Math.min(EXAM_BANK.length, max));
  if (+range.value > +range.max) range.value = range.max;
  const total = Math.max(0, Math.min(+range.value, max));
  $("#totalBig").textContent = total + " 题";
  $("#rangeMax").textContent = (+range.max) + " 题";
  $("#poolInfo").textContent = parts.length ? `已选 ${parts.length} 个作业 · 可用 ${max} 题` : "请至少选择一个作业";
  const counts = allocate(total, avail);
  $("#allocInfo").innerHTML = TYPE_KEYS.map((k, i) =>
    `<span>${k.replace("题", "")} <b>${counts[i]}</b> 题</span>`
  ).join("") + `<span>预计 <b>${Math.max(1, Math.round(total * 1.2))}</b> 分钟</span>`;
  $$("#presetRow .preset").forEach(b => b.classList.toggle("active", +b.dataset.total === total));
  $("#startBtn").disabled = total < 5 || !parts.length;
  const separate = $("#separateToggle").checked;
  $("#startHint").textContent = total < 5
    ? "题量过少，请增加题目或选择更多作业。"
    : separate
      ? "优先抽未做过的题，按单选 → 多选 → 判断 → 填空分节作答；简答题见参考区。"
      : "优先抽未做过的题，各题型混合作答；交卷后显示分数、答案与解析。";
}
''')

    s = replace_function(s, "updateWrongBankUI", '''
function updateWrongBankUI() {
  const list = wrongQuestions();
  const n = list.length;
  $("#wrongBankCount").textContent = n ? `共 ${n} 题` : "暂无错题";
  $("#btnWrongStart").disabled = !n;
  const byType = TYPE_KEYS.map(k => {
    const c = list.filter(x => x.q.type === k).length;
    return `${TYPE_LABELS[k]} ${c}`;
  }).join(" · ");
  $("#wrongBankMeta").textContent = n
    ? `最近答错优先 · ${byType}`
    : "做一套题，答错的题目会自动收录到这里。";
  const pn = EXAM_BANK.filter(q => !q.ok).length;
  const btn = $("#btnPlatformWrong");
  if (btn) {
    btn.textContent = `平台失分题 ${pn}`;
    btn.disabled = !pn;
  }
}
''')

    # syncWrongBank: condition uses stored answers
    s = replace_once(s, "if (!d.ok && d.sel.length) {", "if (!d.ok && d.answered) {")

    s = replace_function(s, "renderQuestion", '''
function renderQuestion() {
  const q = state.paper[state.current];
  if (!q) return;
  const sel = selectionFor(q);
  const isFill = q.type === "填空题";
  $("#examType").textContent = TYPE_LABELS[q.type] || q.type;
  $("#examType").className = "badge gold";
  $("#examPart").textContent = q.part + " · 第 " + q.no + " 题";
  $("#examScore").textContent = formatNum(q.score) + " 分";
  $("#examStem").textContent = q.stem;
  $("#examPosition").textContent = `${state.current + 1} / ${state.paper.length}`;
  $("#examProgress").textContent = `${state.current + 1} / ${state.paper.length}`;
  renderTypeNav(q);
  $("#examHint").textContent = q.type === "多选题"
    ? "多选题：选出全部正确选项，少选、错选均不得分"
    : q.type === "判断题" ? "判断题：选择“对”或“错”"
      : isFill ? "填空题：填写对应答案，按空给分；同义表达或英文缩写也可能得分"
        : "单选题：选出唯一正确选项";
  if (isFill) {
    const vals = q.blanks.map((_, i) => {
      const a = state.answers[q.id];
      return Array.isArray(a) && a[i] ? a[i] : "";
    });
    $("#optionList").innerHTML = `<div class="fill-wrap"><div class="fill-tip">${q.blanks.length > 1 ? `本题有 ${q.blanks.length} 个空，请分别填写。` : "请输入答案；同义表达或英文缩写也可能得分。"}</div>` + q.blanks.map((b, i) =>
      `<label class="fill-row"><span class="fill-no">空 ${i + 1}</span><input class="fill-input" data-blank="${i}" type="text" value="${esc(vals[i])}" autocomplete="off"></label>`
    ).join("") + `</div>`;
  } else {
    $("#optionList").innerHTML = q.options.map((opt, i) => {
      const on = sel.includes(i);
      return `<button type="button" class="option${on ? " selected" : ""}" data-i="${i}" aria-pressed="${on}">
        <span class="opt-mark">${q.type === "判断题" ? (i === 0 ? "√" : "×") : LETTERS[i]}</span>
        <span class="opt-text">${esc(opt)}</span>
      </button>`;
    }).join("");
  }
  $("#btnPrev").disabled = state.current === 0;
  const next = state.paper[state.current + 1];
  $("#btnNext").textContent = !next
    ? "交卷"
    : state.settings.separate !== false && next.type !== q.type ? `进入${TYPE_LABELS[next.type] || next.type}` : "下一题";
  $("#btnNext").classList.toggle("gold", true);
  updateAnsweredCount();
  $("#progressBar").style.width = `${((state.current + 1) / state.paper.length) * 100}%`;
}
''')

    s = replace_function(s, "requestSubmit", '''
function requestSubmit() {
  const blank = state.paper.filter(q => !hasAnswer(q)).length;
  if (blank > 0) {
    $("#confirmText").textContent = `还有 ${blank} 题未作答。未作答题目按 0 分计，确定现在交卷吗？`;
    openModal("confirmModal");
    return;
  }
  submitExam(false);
}
''')

    s = replace_function(s, "submitExam", '''
function submitExam(auto) {
  clearInterval(state.timerId);
  closeModal("confirmModal");
  closeModal("sheetModal");
  const details = state.paper.map((q, idx) => {
    const sel = selectionFor(q);
    const answered = hasAnswer(q);
    const ok = isCorrect(q, sel);
    let earned = ok ? q.score : 0;
    if (!ok && answered && q.type === "填空题") {
      earned = Math.round(q.score * fillCorrectCount(q, sel) / Math.max(1, q.blanks.length) * 100) / 100;
    }
    return { q, idx, sel, answered, ok, earned };
  });
  saveRecent(details.filter(d => d.answered).map(d => d.q.id));
  renderResult(details, auto);
  showScreen("result");
}
''')

    s = replace_function(s, "correctIndices", '''
function correctIndices(q) {
  if (q.type === "判断题") {
    const i = q.options.findIndex(o => o === q.answer);
    return i >= 0 ? [i] : [];
  }
  return q.answer.split("").map(ch => LETTERS.indexOf(ch)).filter(i => i >= 0);
}
''')

    s = replace_function(s, "isCorrect", '''
function isCorrect(q, sel) {
  if (q.type === "填空题") {
    return q.blanks.length > 0 && fillCorrectCount(q, sel) === q.blanks.length;
  }
  if (!sel || !sel.length) return false;
  const correct = correctIndices(q);
  if (q.type === "判断题") return sel.length === 1 && correct.includes(sel[0]);
  return sel.slice().sort((a, b) => a - b).join(",") === correct.slice().sort((a, b) => a - b).join(",");
}
''')

    s = replace_function(s, "userText", '''
function userText(q, sel) {
  if (q.type === "填空题") {
    const arr = Array.isArray(sel) ? sel : [];
    return q.blanks.map((_, i) => `(${i + 1}) ${arr[i] || "未答"}`).join("；");
  }
  if (!sel || !sel.length) return "未作答";
  if (q.type === "判断题") return q.options[sel[0]] || "";
  return sel.slice().sort((a, b) => a - b).map(i => LETTERS[i]).join("");
}
''')

    # renderResult: blank/added and score formatting
    s = replace_once(s, "const blank = details.filter(d => !d.sel.length).length;", "const blank = details.filter(d => !d.answered).length;")
    s = replace_once(s, 'const added = details.filter(d => !d.ok && d.sel.length).length;', 'const added = details.filter(d => !d.ok && d.answered).length;')
    s = replace_once(s, '$("#scoreValue").textContent = score;', '$("#scoreValue").textContent = formatNum(score);')
    s = replace_once(s, '$("#scoreMax").textContent = `/ ${maxScore} 分`;', '$("#scoreMax").textContent = `/ ${formatNum(maxScore)} 分`;')
    s = replace_once(s, '$("#resultSummary").textContent = auto\n    ? `考试时间到，系统已自动交卷。本次答对 ${correct} 题，得 ${score} 分。`\n    : `本次答对 ${correct} 题，答错 ${wrong} 题${blank ? `（其中 ${blank} 题未作答）` : ""}，用时 ${formatTime(used)}。`;', '$("#resultSummary").textContent = auto\n    ? `考试时间到，系统已自动交卷。本次答对 ${correct} 题，得 ${formatNum(score)} 分。`\n    : `本次答对 ${correct} 题，答错 ${wrong} 题${blank ? `（其中 ${blank} 题未作答）` : ""}，用时 ${formatTime(used)}。`;')

    s = replace_function(s, "reviewCard", '''
function reviewCard(d, showAnswer) {
  const q = d.q;
  const isFill = q.type === "填空题";
  const correct = correctIndices(q);
  const optHtml = q.options.map((opt, i) => {
    let cls = "option";
    if (showAnswer && correct.includes(i)) cls += " correct";
    if (showAnswer && d.sel.includes(i) && !correct.includes(i)) cls += " wrong";
    return `<div class="${cls}"><span class="opt-mark">${q.type === "判断题" ? (i === 0 ? "√" : "×") : LETTERS[i]}</span><span class="opt-text">${esc(opt)}</span></div>`;
  }).join("");
  const mine = userText(q, d.sel);
  const right = q.answer;
  const optLabel = i => q.type === "判断题" ? `“${q.options[i]}”` : `${LETTERS[i]}「${q.options[i]}」`;
  const missing = correct.filter(i => !d.sel.includes(i));
  const extra = d.sel.filter(i => !correct.includes(i));
  let diag = "";
  if (!d.ok) {
    if (!d.answered) diag = "本题未作答。建议先抓题干关键词，再对照正确选项理解。";
    else if (isFill) diag = `填空题共 ${q.blanks.length} 个空，你答对 ${fillCorrectCount(q, d.sel)} 个。请对照参考答案与解析。`;
    else if (q.type === "判断题") diag = `你选择了${optLabel(d.sel[0])}，正确判断是${optLabel(correct[0])}。`;
    else if (q.type === "单选题") diag = `你选择了${optLabel(d.sel[0])}，正确选项是${optLabel(correct[0])}。`;
    else if (missing.length && extra.length) diag = `漏选：${missing.map(optLabel).join("、")}；错选：${extra.map(optLabel).join("、")}。`;
    else if (missing.length) diag = `漏选：${missing.map(optLabel).join("、")}。多选题必须选全，少选不得分。`;
    else if (extra.length) diag = `错选：${extra.map(optLabel).join("、")}。这些选项不属于本题的正确答案。`;
  }
  const detail = KP_DETAIL[q.kp] || "";
  const optNotes = Array.isArray(q.optionExplain) ? q.optionExplain : [];
  const correctText = isFill
    ? q.answer
    : q.type === "判断题" ? q.answer : correct.map(i => `${LETTERS[i]}「${q.options[i]}」`).join("、");
  return `<div class="review-card">
    <div class="review-head">
      <span class="idx">第 ${d.idx + 1} 题</span>
      <span class="badge">${esc(TYPE_LABELS[q.type] || q.type)}</span>
      <span class="tag ${d.ok ? "right" : "wrong"}">${d.ok ? "答对" : (d.earned > 0 ? "部分得分" : "答错")}</span>
    </div>
    <div class="review-stem">${esc(q.stem)}</div>
    ${isFill ? "" : `<div class="options">${optHtml}</div>`}
    <div class="answer-line">
      <span>你的答案：<b class="${d.ok ? "ok" : "mine"}">${esc(mine)}</b></span>
      <span>正确答案：<b class="ok">${esc(right)}</b></span>
      <span>得分：<b>${formatNum(d.earned)} / ${formatNum(q.score)}</b></span>
    </div>
    ${q.my ? `<div class="review-note">平台原作答：${esc(q.my)}（${q.ok ? "平台判为答对" : "平台判为失分"}）</div>` : ""}
    ${diag ? `<div class="review-diag"><b>作答诊断</b>${esc(diag)}</div>` : ""}
    ${optNotes.length ? `<div class="review-detail"><div class="review-detail-head">逐项解析</div><div class="review-opt-list">${optNotes.map((t, i) => `<div><b>${q.type === "判断题" ? (i === 0 ? "对" : "错") : LETTERS[i]}</b>　${esc(t)}</div>`).join("")}</div><div class="opt-answer"><b>正确答案</b>${esc(correctText)}</div></div>` : ""}
    ${q.explain ? `<div class="review-detail"><div class="review-detail-head">本题解析</div><p>${esc(q.explain)}</p></div>` : ""}
    ${q.teacher ? `<div class="review-detail"><div class="review-detail-head">教师批语</div><p>${esc(q.teacher)}</p></div>` : ""}
    ${detail ? `<div class="review-detail"><div class="review-detail-head">知识点详解 · ${esc(q.kp)}</div><p>${esc(detail)}</p></div>` : ""}
    <div class="review-kp">知识点：${esc(q.kp)} · 来源：${esc(q.part)} 第 ${q.no} 题</div>
  </div>`;
}
''')

    s = replace_function(s, "renderSheet", '''
function renderSheet() {
  const answered = state.paper.filter(q => hasAnswer(q)).length;
  $("#sheetAnswered").textContent = answered;
  $("#sheetBlank").textContent = state.paper.length - answered;
  $("#sheetTotal").textContent = state.paper.length;
  const groups = state.settings.separate === false
    ? [{ label: "", items: state.paper.map((q, i) => ({ q, i })) }]
    : TYPE_KEYS.map(k => ({
        label: TYPE_LABELS[k] || k,
        items: state.paper.map((q, i) => ({ q, i })).filter(o => o.q.type === k),
      })).filter(g => g.items.length);
  $("#sheetGrid").innerHTML = groups.map(g => {
    const done = g.items.filter(o => hasAnswer(o.q)).length;
    const cells = g.items.map(o => {
      const on = hasAnswer(o.q);
      return `<button type="button" class="sheet-cell${on ? " answered" : ""}${o.i === state.current ? " current" : ""}" data-i="${o.i}">${o.i + 1}</button>`;
    }).join("");
    const head = g.label
      ? `<div class="sheet-group-head"><b>${g.label}</b><span>已答 ${done} / ${g.items.length}</span></div>`
      : "";
    return `<div class="sheet-group">${head}<div class="sheet-grid">${cells}</div></div>`;
  }).join("");
}
''')

    # startWrongExam existing; add platform mode + short ref before initSetup
    extra = '''
function startPlatformWrong() {
  const list = EXAM_BANK.filter(q => !q.ok);
  if (!list.length) return;
  state.mode = "platform";
  const settings = {
    total: list.length,
    parts: PART_ORDER.filter(p => list.some(q => q.part === p)),
    minutes: 0,
    shuffle: $("#shuffleToggle").checked,
    separate: $("#separateToggle").checked
  };
  beginExam(orderWrongPaper(list, settings), settings);
}
function renderShortRef() {
  const list = BANK.filter(q => q.type === "简答题");
  $("#shortRefList").innerHTML = list.map(q => `<div class="short-ref">
    <div class="review-head"><span class="idx">${esc(q.part)} · 第 ${q.no} 题</span><span class="badge gold">简答题</span></div>
    <div class="review-stem">${esc(q.stem)}</div>
    <div class="short-block"><b>平台参考答案</b><p>${esc(q.answer)}</p></div>
    ${q.my ? `<div class="short-block"><b>平台原作答</b><p>${esc(q.my)}</p></div>` : ""}
    ${q.teacher ? `<div class="short-block"><b>教师批语</b><p>${esc(q.teacher)}</p></div>` : ""}
    ${q.explain ? `<div class="short-block"><b>解析</b><p>${esc(q.explain)}</p></div>` : ""}
  </div>`).join("") || `<p>暂无简答题。</p>`;
}
'''
    s = replace_once(s, "function initSetup() {", extra + "\nfunction initSetup() {")

    s = replace_function(s, "initSetup", '''
function initSetup() {
  $("#partList").innerHTML = PART_ORDER.map(p => {
    const n = poolFor([p]).length;
    return `<label class="part-item checked"><input type="checkbox" value="${esc(p)}" checked><span class="pname">${esc(p)}</span><span class="pcount">${n} 题</span></label>`;
  }).join("");
  $("#partList").addEventListener("change", e => {
    if (e.target.matches("input")) {
      e.target.closest(".part-item").classList.toggle("checked", e.target.checked);
      updateSetup();
    }
  });
  $$("#presetRow .preset").forEach(btn => btn.addEventListener("click", () => {
    $("#totalRange").value = btn.dataset.total;
    const suggested = { 20: 30, 30: 45, 50: 60, 100: 120, 222: 0 }[+btn.dataset.total];
    if (suggested !== undefined) $("#minutesSelect").value = String(suggested);
    updateSetup();
  }));
  $("#totalRange").addEventListener("input", updateSetup);
  $("#separateToggle").addEventListener("change", updateSetup);
  $("#btnAllParts").addEventListener("click", () => {
    const boxes = $$("#partList input");
    const all = boxes.every(b => b.checked);
    boxes.forEach(b => { b.checked = !all; b.closest(".part-item").classList.toggle("checked", !all); });
    updateSetup();
  });
  updateSetup();
}
''')

    s = replace_function(s, "bind", '''
function bind() {
  $("#startBtn").addEventListener("click", startExam);
  $("#optionList").addEventListener("click", e => {
    const btn = e.target.closest(".option");
    if (btn) choose(+btn.dataset.i);
  });
  $("#optionList").addEventListener("input", e => {
    const input = e.target.closest(".fill-input");
    if (!input) return;
    const q = state.paper[state.current];
    if (!q || q.type !== "填空题") return;
    const i = +input.dataset.blank;
    const arr = Array.from({ length: q.blanks.length }, (_, k) => (state.answers[q.id] && state.answers[q.id][k]) || "");
    arr[i] = input.value;
    if (arr.some(v => v.trim())) state.answers[q.id] = arr;
    else delete state.answers[q.id];
    updateAnsweredCount();
  });
  $("#btnPrev").addEventListener("click", () => go(-1));
  $("#btnNext").addEventListener("click", () => go(1));
  $("#typeTabs").addEventListener("click", e => {
    const btn = e.target.closest(".type-tab");
    if (!btn) return;
    state.current = +btn.dataset.start;
    renderQuestion();
  });
  $("#btnSheet").addEventListener("click", () => { renderSheet(); openModal("sheetModal"); });
  $("#btnSheetTop").addEventListener("click", () => { renderSheet(); openModal("sheetModal"); });
  $("#btnSubmitTop").addEventListener("click", requestSubmit);
  $("#closeSheet").addEventListener("click", () => closeModal("sheetModal"));
  $("#sheetModal").addEventListener("click", e => { if (e.target.id === "sheetModal") closeModal("sheetModal"); });
  $("#sheetGrid").addEventListener("click", e => {
    const btn = e.target.closest(".sheet-cell");
    if (!btn) return;
    state.current = +btn.dataset.i;
    closeModal("sheetModal");
    renderQuestion();
  });
  $("#confirmStay").addEventListener("click", () => closeModal("confirmModal"));
  $("#confirmSubmit").addEventListener("click", () => submitExam(false));
  $("#confirmModal").addEventListener("click", e => { if (e.target.id === "confirmModal") closeModal("confirmModal"); });
  $("#btnRetry").addEventListener("click", () => {
    if (state.mode === "wrong") startWrongExam();
    else if (state.mode === "platform") startPlatformWrong();
    else startExam();
  });
  $("#btnSetup").addEventListener("click", () => showScreen("setup"));
  $("#btnWrongList").addEventListener("click", openWrongModal);
  $("#btnWrongStart").addEventListener("click", startWrongExam);
  $("#btnPlatformWrong").addEventListener("click", startPlatformWrong);
  $("#btnShortRef").addEventListener("click", () => { renderShortRef(); openModal("shortModal"); });
  $("#closeShort").addEventListener("click", () => closeModal("shortModal"));
  $("#shortModal").addEventListener("click", e => { if (e.target.id === "shortModal") closeModal("shortModal"); });
  $("#btnResultWrong").addEventListener("click", openWrongModal);
  $("#closeWrong").addEventListener("click", () => closeModal("wrongModal"));
  $("#wrongModal").addEventListener("click", e => { if (e.target.id === "wrongModal") closeModal("wrongModal"); });
  $("#startWrongModal").addEventListener("click", () => { closeModal("wrongModal"); startWrongExam(); });
  $("#clearWrong").addEventListener("click", () => {
    if (!wrongQuestions().length) return;
    if (!window.confirm("确定清空错题库吗？此操作不可撤销。")) return;
    wrongBank = {};
    saveWrongStore();
    updateWrongBankUI();
    renderWrongBankModal();
  });
  $("#wrongBankList").addEventListener("click", e => {
    const btn = e.target.closest("[data-remove]");
    if (!btn) return;
    delete wrongBank[btn.dataset.remove];
    saveWrongStore();
    updateWrongBankUI();
    renderWrongBankModal();
  });
  $("#bankTotal").textContent = BANK.length;
  updateWrongBankUI();

  document.addEventListener("keydown", e => {
    if (state.screen !== "exam") return;
    if (e.key === "ArrowLeft") { e.preventDefault(); go(-1); }
    else if (e.key === "ArrowRight") { e.preventDefault(); go(1); }
    else if (["1", "2", "3", "4", "5"].includes(e.key)) {
      const q = state.paper[state.current];
      const i = +e.key - 1;
      if (q.options && i < q.options.length) choose(i);
    }
  });
  window.addEventListener("beforeunload", e => {
    if (e.screen === "exam") { e.preventDefault(); e.returnValue = ""; }
  });
}
''')

    # add EXAM_BANK after BANK_BY_ID
    s = replace_once(s, "const BANK_BY_ID = new Map(BANK.map(q => [q.id, q]));", "const BANK_BY_ID = new Map(BANK.map(q => [q.id, q]));\nconst EXAM_BANK = BANK.filter(q => q.exam !== false);")
    # type nav roman supports 5 types and type count
    s = replace_once(s, 'section.innerHTML = `第${["一", "二", "三"][types.indexOf(q.type)]}部分　${TYPE_LABELS[q.type] || q.type}<small>本部分 ${pos} / ${group.length} 题</small>`;', 'section.innerHTML = `第${["一", "二", "三", "四", "五"][types.indexOf(q.type)]}部分　${TYPE_LABELS[q.type] || q.type}<small>本部分 ${pos} / ${group.length} 题</small>`;')
    # bank stats dynamic after bankTotal
    s = replace_once(s, '$("#bankTotal").textContent = BANK.length;\n  updateWrongBankUI();', '$("#bankTotal").textContent = BANK.length;\n  $("#partCount").textContent = PART_ORDER.length;\n  $("#typeCount").textContent = new Set(BANK.map(q => q.type)).size;\n  $("#typeStats").textContent = ["单选题","多选题","判断题","填空题","简答题"].map(k => `${k} ${BANK.filter(q => q.type === k).length}`).join(" · ");\n  updateWrongBankUI();')
    # startExam uses no change; startWrong mode normal? when wrong exam retry okay.
    # title state mode platform result kicker
    s = replace_once(s, '$("#resultKicker").textContent = state.mode === "wrong" ? "错题重练结果" : "本次模考结果";', '$("#resultKicker").textContent = state.mode === "wrong" ? "错题重练结果" : state.mode === "platform" ? "平台失分题重练结果" : "本次刷题结果";')
    # wrongResultText mode platform wording
    s = replace_once(s, '$("#wrongResultText").textContent = state.mode === "wrong"', '$("#wrongResultText").textContent = state.mode === "wrong"')
    s = replace_once(s, '本次 ${added} 道答错题已自动加入错题库。', '本次 ${added} 道答错题已自动加入错题库。')
    # wrong modal text "错题重练时..." okay
    return s


def main():
    questions, chapters = load_bank()
    assert len(questions) == 223, len(questions)
    counts = Counter(q["type"] for q in questions)
    (DATA / "bank.json").write_text(json.dumps(questions, ensure_ascii=False, indent=2), encoding="utf-8")
    course = {
        "title": "人工智能导论 · 作业题库",
        "total": len(questions),
        "exam_total": sum(1 for q in questions if q["exam"]),
        "chapters": chapters,
        "types": dict(counts),
        "source": "人工智能导论_作业题库总览.md（6 份作业，综合作业1、2 已剔除）",
    }
    (DATA / "course.json").write_text(json.dumps(course, ensure_ascii=False, indent=2), encoding="utf-8")
    html = build_html(questions, chapters)
    (OUT / "index.html").write_text(html, encoding="utf-8")
    (ROOT.parent / "人工智能导论_刷题网站.html").write_text(html, encoding="utf-8")
    (OUT / "data").mkdir(exist_ok=True)
    (OUT / "data" / "bank.json").write_text(json.dumps(questions, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "data" / "course.json").write_text(json.dumps(course, ensure_ascii=False, indent=2), encoding="utf-8")
    print("questions", len(questions), "exam", course["exam_total"], "types", dict(counts))
    print("chapters", [(c["name"], c["count"]) for c in chapters])
    print("wrote", OUT / "index.html")


if __name__ == "__main__":
    main()
