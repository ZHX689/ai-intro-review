(function () {
  const q = BANK.find(x => x.id === 'A1-36');
  beginExam([q], { total: 1, parts: [q.part], minutes: 0, shuffle: false, separate: false });
  const inputs = [...document.querySelectorAll('#optionList .fill-input')];
  inputs[0].value = '100101';
  inputs[0].dispatchEvent(new Event('input', { bubbles: true }));
  inputs[1].value = '24';
  inputs[1].dispatchEvent(new Event('input', { bubbles: true }));
  submitExam(false);
  const card = document.querySelector('#wrongList .review-card');
  if (card) window.scrollTo(0, card.offsetTop - 20);
})()
