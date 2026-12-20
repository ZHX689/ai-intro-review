(async () => {
  const out = {};
  const q = BANK.find(x => x.id === 'A1-36');
  beginExam([q], { total: 1, parts: [q.part], minutes: 0, shuffle: false, separate: false });
  out.inputs = document.querySelectorAll('#optionList .fill-input').length;
  const inputs = [...document.querySelectorAll('#optionList .fill-input')];
  inputs[0].value = '100101';
  inputs[0].dispatchEvent(new Event('input', { bubbles: true }));
  inputs[1].value = '24';
  inputs[1].dispatchEvent(new Event('input', { bubbles: true }));
  out.stored = state.answers[q.id];
  out.blankCount = q.blanks.length;
  out.correctCount = fillCorrectCount(q, state.answers[q.id]);
  submitExam(false);
  out.earned = document.querySelector('#scoreValue').textContent;
  out.reviewText = document.querySelector('#wrongList').textContent.slice(0, 80);
  // alias / short answer normalization
  const q2 = BANK.find(x => x.id === 'A1-41');
  out.alias = { q: q2.id, blanks: q2.blanks, good: fillCorrectCount(q2, ['计算', '储存']), full: fillCorrectCount(q2, ['运算', '存储']) };
  const q3 = BANK.find(x => x.id === 'A5-37');
  out.other = q3 ? {id: q3.id, blanks:q3.blanks} : null;
  return out;
})()
