function createManual({state: getState, act}) {
  function buildKeys() {
    const key = (name, n, shift, mask) => h('button', {className: 'key', 'data-key': shift + ',' + mask,
      onclick: () => act('manual_choose', shift, mask)}, name, h('b', {textContent: n}));
    $('#shifts').append(key('SHIFT', 1, 1, 0), key('SHIFT', 2, 2, 0));
    for (let bit = 0; bit < 7; bit++) $('#subs').append(key('SubSHIFT', bit + 1, 0, 1 << bit));
  }
  function renderManual() {
    const m = getState().manual;
    fillSticks($('#manual-stick'), getState().sticks, m.pid);
    $('#manual-stick').disabled = m.all || !getState().sticks.length;
    $('#manual-all').checked = m.all;
    $('#manual-live').checked = m.live && !getState().demo;
    $('#manual-live').disabled = getState().demo;
    for (const node of document.querySelectorAll('.key')) {
      node.classList.toggle('on', node.dataset.key === String(m.active));
      node.disabled = getState().armed || getState().unresolved || !getState().sticks.length;
    }
    $('#hex-title').textContent = getState().demo || !m.live ? 'Preview, nothing is sent' : 'Selected modifier';
    $('#hex').textContent = m.hex;
    const list = $('#history'), key = JSON.stringify(m.history);
    if (list.dataset.key !== key) {
      list.dataset.key = key;
      list.replaceChildren(...m.history.map(e => h('li', {}, h('span', {textContent: e.time}), h('b', {textContent: e.label}),
        h('span'), h('span', {textContent: e.scope}))));
    }
  }


  buildKeys();
  $('#manual-stick').onchange = e => act('manual_target', e.target.value, getState().manual.all);
  $('#manual-all').onchange = e => act('manual_target', getState().manual.pid, e.target.checked);
  $('#manual-live').onchange = e => act('manual_output', e.target.checked);
  $('#manual-clear').onclick = () => act('clear');

  return renderManual;
}
