let C, S, screens;
let epoch = 0, noteId = 0, toastTimer;
let queue = Promise.resolve();
function act(name, ...args) {
  queue = queue.then(async () => {
    epoch++;
    try {
      S = await pywebview.api.act(name, args);
      render();
    } catch (err) {
      toastText('The window lost contact with Star Seat Link. Close it and open it again.', 'bad');
    } finally {
      epoch++;
    }
  });
  return queue;
}
async function poll() {
  const started = epoch;
  try {
    const next = await pywebview.api.state();
    if (started === epoch && started % 2 === 0) { S = next; render(); }
  } catch (err) {
    toastText('The window lost contact with Star Seat Link.', 'bad');
  } finally {
    setTimeout(poll, 150);
  }
}
// Frame

function render() {
  for (const tab of $('#tabs').children) tab.classList.toggle('on', tab.dataset.page === S.page);
  for (const page of document.querySelectorAll('.page')) page.classList.toggle('on', page.id === 'page-' + S.page);
  $('#link').className = 'link ' + (S.status === 'Live' || S.demo ? 'live' : S.connected ? 'wait' : '');
  $('#link span').textContent = S.demo ? 'Demo, nothing is sent' : 'Star Citizen: ' + S.status;
  const cards = $('#sticks'), key = JSON.stringify([S.sticks, S.scanning]);
  if (cards.dataset.key !== key) {
    cards.dataset.key = key;
    cards.replaceChildren(...S.sticks.map(s => h('div', {className: 'stick'}, h('b', {textContent: s.name}),
      h('small', {textContent: s.live ? 'Connected, live LEDs on' : 'Connected'}),
      h('span', {className: s.output === 'Off' ? '' : 'on', textContent: s.output === 'Off' ? 'No modifier' : s.output}))));
    if (!S.sticks.length) cards.append(h('div', {className: 'stick none', textContent: S.scanning ? 'Looking for controllers…' : 'No VKB controller connected'}));
  }
  screens[S.page]();
  if (S.note.id !== noteId) {
    noteId = S.note.id;
    const toast = $('#toast');
    toast.textContent = S.note.text;
    toast.className = 'toast on ' + S.note.level;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toast.classList.remove('on'), S.note.level === 'bad' ? 8000 : 3500);
  }
}
function wire() {
  for (const tab of $('#tabs').children) tab.onclick = () => act('open_page', tab.dataset.page);
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && !$('#ask').open) act('release'); });
  document.addEventListener('contextmenu', e => { if (e.target.id !== 'secret') e.preventDefault(); });
}
window.addEventListener('pywebviewready', async () => {
  C = await pywebview.api.boot();
  S = await pywebview.api.state();
  const context = {catalog: C, state: () => S, act};
  screens = {game: createGame(context), manual: createManual(context), leds: createLeds(context)};
  wire();
  render();
  poll();
});
