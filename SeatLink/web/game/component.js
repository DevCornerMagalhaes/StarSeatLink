function createGame({catalog: C, state: getState, act}) {
  let stick = '';
  const OFF = [0, 0];
  function buildMatrix() {
    const grid = $('#matrix');
    grid.append(h('header'), h('header', {textContent: 'SHIFT'}));
    for (let n = 1; n <= 7; n++) grid.append(h('header', {textContent: 'Sub ' + n}));
    for (const [mode, color] of Object.entries(C.modes)) {
      grid.append(h('div', {className: 'mode', 'data-mode': mode, '--c': color}, h('i'), mode));
      const seg = h('div', {className: 'seg', 'data-mode': mode, '--c': color});
      ['Off', '1', '2'].forEach((label, shift) => seg.append(h('button', {textContent: label,
        onclick: () => act('set_mapping', stick, mode, shift, mapping(mode)[1])})));
      grid.append(seg);
      for (let bit = 0; bit < 7; bit++) {
        grid.append(h('button', {className: 'cell', textContent: bit + 1, 'data-mode': mode, 'data-bit': bit, '--c': color,
          'aria-label': `${mode} Sub ${bit + 1}`,
          onclick: () => act('set_mapping', stick, mode, mapping(mode)[0], mapping(mode)[1] ^ (1 << bit))}));
      }
    }
  }
  const mapping = mode => (getState().send_all ? getState().shared[mode] : getState().maps[mode][stick]) ?? OFF;

  function renderGame() {
    stick = plugged(getState().sticks, stick);
    document.documentElement.style.setProperty('--mode', C.modes[getState().mode] ?? '#60e2ef');
    $('#mode').textContent = getState().mode ?? (getState().checking ? 'Checking seat…' : 'No mode yet');
    $('#mode').className = getState().mode ? '' : 'idle';
    $('#seat').textContent = [getState().seat, getState().seat_name].filter(Boolean).join('  ·  ') || getState().status;
    $('#connect').hidden = getState().demo || getState().connected;
    $('#pass-hint').hidden = getState().demo || getState().connected;
    $('#disconnect').hidden = !getState().connected;
    $('#sample').hidden = !getState().demo;
    const readings = Object.entries(getState().readings).filter(([key]) => key !== 'Seat mode');
    $('#readings').replaceChildren(...readings.flatMap(([k, v]) => [h('dt', {textContent: k}), h('dd', {textContent: v})]));
    $('#arm').className = getState().armed ? 'arm on' : 'arm';
    $('#arm b').textContent = getState().armed ? 'Automatic output on' : 'Enable automatic output';
    $('#arm span').textContent = getState().unresolved ? 'Clear pending, check the modifiers' :
      getState().armed ? 'Click to stop and clear' : 'Off. No modifiers are sent.';
    fillSticks($('#game-stick'), getState().sticks, stick);
    $('#game-stick').disabled = getState().armed || getState().send_all || !getState().sticks.length;
    $('#game-all').checked = getState().send_all;
    $('#game-all').disabled = getState().armed;
    const locked = getState().armed || (!getState().send_all && !stick);
    for (const node of $('#matrix').querySelectorAll('[data-mode]')) {
      const [shift, mask] = mapping(node.dataset.mode);
      if (node.className.startsWith('mode')) node.classList.toggle('now', node.dataset.mode === getState().mode);
      else if (node.classList.contains('seg')) [...node.children].forEach((b, i) => {
        b.classList.toggle('on', i === shift);
        b.disabled = locked;
      });
      else {
        node.classList.toggle('on', Boolean(mask & (1 << node.dataset.bit)));
        node.disabled = locked;
      }
    }
    $('#save').classList.toggle('dirty', getState().dirty);
  }


  buildMatrix();
  $('#connect').onsubmit = e => { e.preventDefault(); const value = $('#secret').value; $('#secret').value = ''; act('connect', value); };
  $('#disconnect').onclick = () => act('disconnect');
  $('#sample').onclick = () => act('next_sample');
  $('#game-stick').onchange = e => { stick = e.target.value; renderGame(); };
  $('#game-all').onchange = e => act('set_send_all', e.target.checked, stick);
  $('#save').onclick = () => act('save_mappings');
  $('#clear').onclick = () => act('clear');
  $('#arm').onclick = async () => {
    if (getState().armed) act('clear');
    else if (getState().demo || await ask('Enable automatic output', 'Star Seat Link will send the mapping of each mode to the connected sticks. This can override modifiers held on the sticks. Release their buttons first.', 'Enable')) act('arm');
  };

  return renderGame;
}
