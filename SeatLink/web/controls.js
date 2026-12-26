function h(tag, props = {}, ...kids) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (key.startsWith('--')) node.style.setProperty(key, value);
    else if (key in node) node[key] = value;
    else node.setAttribute(key, value);
  }
  node.append(...kids);
  return node;
}
function svg(tag, attrs, ...kids) {
  const node = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
  node.append(...kids);
  return node;
}

function toastText(text, level) {
  const toast = $('#toast');
  toast.textContent = text;
  toast.className = 'toast on ' + level;
}
function ask(title, text, yes) {
  const box = $('#ask');
  box.querySelector('h2').textContent = title;
  box.querySelector('p').textContent = text;
  box.querySelector('.main').textContent = yes;
  box.returnValue = 'no';
  box.showModal();
  return new Promise(done => box.addEventListener('close', () => done(box.returnValue === 'yes'), {once: true}));
}

// Shared controls

function fillSticks(select, sticks, value) {
  const key = JSON.stringify(sticks.map(s => [s.pid, s.name]));
  if (select.dataset.key !== key) {
    select.dataset.key = key;
    select.replaceChildren(...sticks.map(s => h('option', {value: s.pid, textContent: s.name})));
    if (!sticks.length) select.append(h('option', {value: '', textContent: 'No controller'}));
  }
  if (select.value !== value) select.value = value;
}
const plugged = (sticks, pid) => sticks.some(s => s.pid === pid) ? pid : sticks[0]?.pid ?? '';
