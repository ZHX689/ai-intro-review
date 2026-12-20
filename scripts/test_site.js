(async () => {
  const out = {};
  out.initial = {
    total: BANK.length,
    examTotal: EXAM_BANK.length,
    parts: PART_ORDER.length,
    partRows: document.querySelectorAll('#partList input').length,
    typeStats: document.querySelector('#typeStats').textContent,
    activePresets: [...document.querySelectorAll('#presetRow .preset.active')].map(b => b.textContent),
    platformWrong: document.querySelector('#btnPlatformWrong').textContent,
    wrongCount: document.querySelector('#wrongBankCount').textContent,
  };
  // 开始一套标准卷
  document.querySelector('#startBtn').click();
  out.exam = { screen: state.screen, length: state.paper.length };
  const wrongId = state.paper[0].id;
  for (const q of state.paper) {
    let sel;
    if (q.type === '填空题') {
      sel = q.blanks.map(b => b[0]);
    } else if (q.type === '多选题') {
      sel = correctIndices(q);
    } else if (q.type === '判断题') {
      sel = correctIndices(q);
    } else {
      sel = correctIndices(q);
    }
    if (q.id === wrongId) {
      if (q.type === '填空题') sel = q.blanks.map(() => '错误答案');
      else if (q.type === '多选题') sel = sel.length > 1 ? sel.slice(0, -1) : [(sel[0] + 1) % q.options.length];
      else sel = [(sel[0] + 1) % q.options.length];
    }
    state.answers[q.id] = sel;
  }
  // 检查填空题渲染
  const fillQ = state.paper.find(q => q.type === '填空题');
  out.fill = { exists: !!fillQ, blanks: fillQ ? fillQ.blanks.length : 0 };
  state.current = state.paper.indexOf(fillQ);
  renderQuestion();
  out.fill.inputs = document.querySelectorAll('#optionList .fill-input').length;
  submitExam(false);
  out.result = {
    screen: state.screen,
    wrongCount: document.querySelector('#wrongBankCount').textContent,
    wrongCards: document.querySelectorAll('#wrongList .review-card').length,
    score: document.querySelector('#scoreValue').textContent,
    wrongResult: document.querySelector('#wrongResultText').textContent,
    stored: Object.keys(JSON.parse(localStorage.getItem('ai_intro_wrong_v1') || '{}')).length,
  };
  // 错题重练
  showScreen('setup');
  document.querySelector('#btnWrongStart').click();
  out.retrain = { screen: state.screen, mode: state.mode, length: state.paper.length, id: state.paper[0] && state.paper[0].id };
  // 简答题参考
  showScreen('setup');
  document.querySelector('#btnShortRef').click();
  out.shortRef = {
    visible: !document.querySelector('#shortModal').hidden,
    length: document.querySelector('#shortRefList').textContent.length,
    hasAnswer: document.querySelector('#shortRefList').textContent.includes('智能家居'),
  };
  document.querySelector('#closeShort').click();
  // 平台失分题
  document.querySelector('#btnPlatformWrong').click();
  out.platformRetrain = { screen: state.screen, mode: state.mode, length: state.paper.length };
  return out;
})()
