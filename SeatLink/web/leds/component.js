function createLeds({catalog: C, state: getState, act}) {
  const LEFT = -1, RIGHT = -2, NONE = 'Unassigned';
  let led = {pid: '', lamp: null, join: false, source: NONE, rows: [], color: ''};
  let preview = null;

  const lampName = i => i < 0 ? C.lamps[i] : `${C.lamps[i]}  ·  #${i}`;
  const paired = () => led.lamp < 0 && led.join;

  function selectBoard(pid) {
    led.pid = pid;
    drawBoard($('#board'), C.boards[pid], lampName, selectLamp);
    selectLamp(pid === '0205' ? 17 : 10);
  }
  function selectLamp(i) {
    led.lamp = i;
    led.join = i < 0 && getState().lights[led.pid].linked;
    led.color = C.colors[i][1];
    loadRule();
  }
  function loadRule() {
    const state = getState().lights[led.pid];
    preview = null;
    if (paired()) {
      const red = state.pairs[LEFT], blue = state.pairs[RIGHT];
      led.source = red ? red[0] : NONE;
      led.rows = red ? red[1].map(([c, p], j) => [c !== 'Off', blue[1][j][0] !== 'Off', p]) : [];
    } else {
      const rule = state.rules[led.lamp];
      led.source = rule ? rule[0] : NONE;
      led.rows = rule ? rule[1].map(row => [...row]) : [];
    }
    buildRules();
    renderLeds();
  }
  function changeSource(source) {
    led.source = source;
    if (source === NONE) led.rows = [];
    else if (paired()) led.rows = C.signals[source].map(() => [false, false, 'Steady']);
    else led.rows = C.presets[led.lamp][source].map(row => [...row]);
    preview = null;
    buildRules();
    renderLeds();
  }
  function showPreview(j) {
    const row = led.rows[j];
    const values = paired() ? {[LEFT]: [row[0] ? 'Red' : 'Off', row[2]], [RIGHT]: [row[1] ? 'Blue' : 'Off', row[2]]} : {[led.lamp]: row};
    preview = {until: Date.now() + 3000, values};
    renderLeds();
  }
  function swatch(color, on, click) {
    return h('button', {className: on ? 'sw on' : 'sw', title: color, 'aria-label': color, 'aria-pressed': on, '--b': C.palette[color], onclick: click});
  }
  function buildRules() {
    const states = C.signals[led.source] ?? [];
    $('#lamp').textContent = paired() ? 'Base lights' : lampName(led.lamp);
    $('#join-row').hidden = led.lamp >= 0;
    $('#join').checked = led.join;
    $('#source').value = led.source;
    $('#led-save').textContent = paired() ? 'Save base pair' : 'Save LED';
    $('#led-group').hidden = led.lamp < 17;
    $('#rules').replaceChildren(...states.map((state, j) => {
      const row = led.rows[j], edit = (k, value) => { row[k] = value; buildRules(); showPreview(j); };
      const swatches = paired()
        ? [swatch('Red', row[0], () => edit(0, !row[0])), swatch('Blue', row[1], () => edit(1, !row[1]))]
        : C.colors[led.lamp].map(color => swatch(color, row[0] === color, () => edit(0, color)));
      const last = row.length - 1;
      const pattern = h('select', {'aria-label': state + ' pattern', onchange: e => edit(last, e.target.value)},
        ...C.patterns.map(p => h('option', {textContent: p, selected: p === row[last]})));
      return h('div', {className: 'rule', 'data-state': state},
        h('button', {textContent: state, title: 'Preview on the diagram', onclick: () => showPreview(j)}),
        h('div', {className: 'swatches'}, ...swatches), pattern);
    }));
    if (!states.length) $('#rules').append(h('p', {className: 'hint', textContent: 'Star Seat Link leaves this light alone. Choose a source to give it a rule.'}));
    $('#test-color').replaceChildren(...C.colors[led.lamp].slice(1).map(color =>
      swatch(color, led.color === color, () => { led.color = color; buildRules(); renderLeds(); })));
  }
  function renderLeds() {
    const sticks = getState().sticks.filter(s => s.leds), pid = plugged(sticks, led.pid);
    $('#board').style.display = $('#editor').style.display = pid ? '' : 'none';
    $('#led-empty').hidden = Boolean(pid);
    fillSticks($('#led-stick'), sticks, pid);
    $('#led-stick').disabled = !pid;
    $('#led-live').disabled = !pid;
    if (!pid) { led.pid = ''; $('#led-live').checked = false; return; }
    if (pid !== led.pid) { selectBoard(pid); return; }
    const state = getState().lights[pid];
    if (preview && Date.now() > preview.until) preview = null;
    const values = {...state.values, ...preview?.values};
    for (const node of document.querySelectorAll('.lamp')) {
      const i = Number(node.dataset.lamp), [color, pattern] = values[i] ?? ['Off', 'Steady'], bulb = node.querySelector('.bulb');
      node.classList.toggle('sel', i === led.lamp || (paired() && i < 0));
      node.classList.toggle('assigned', state.assigned.includes(i));
      bulb.setAttribute('class', 'bulb' + (color === 'Off' ? '' : ' lit' + ({'Slow blink': ' slow', 'Fast blink': ' fast'}[pattern] ?? '')));
      bulb.style.setProperty('--b', C.palette[color]);
    }
    const now = getState().readings[led.source];
    $('#led-reading').textContent = led.source === NONE ? '' : `Now: ${now ?? 'unavailable'}`;
    for (const row of document.querySelectorAll('.rule')) row.classList.toggle('now', row.dataset.state === now);
    $('#led-live').checked = state.live;
    $('#led-save').disabled = $('#led-group').disabled = state.live;
    $('#led-test').disabled = $('#led-both').disabled = state.live || state.testing || getState().demo;
  }
  async function saveLed(group) {
    const signal = led.source === NONE ? null : led.source;
    if (paired()) await act('led_save_pair', led.pid, signal, led.rows);
    else await act('led_save', led.pid, led.lamp, signal, led.rows, group);
  }
  async function testLed(both) {
    const name = both ? 'both base lights' : C.lamps[led.lamp];
    if (await ask('Test ' + name, 'The light turns on for 3 seconds, then Off. Its native rule may stay overridden until you power cycle the stick.', 'Test'))
      act('led_test', led.pid, led.lamp, led.color, both);
  }



  $('#led-stick').onchange = e => selectBoard(e.target.value);
  $('#led-stop').onclick = () => act('led_stop');
  $('#led-live').onchange = async e => {
    const on = e.target.checked;
    if (!on || await ask('Enable live LEDs', 'Saved rules will override the lights on this stick. Native lights may need a power cycle to return.', 'Enable')) act('led_live', led.pid, on);
    else e.target.checked = false;
  };
  $('#join').onchange = e => { led.join = e.target.checked; loadRule(); };
  $('#source').append(...[NONE, ...Object.keys(C.signals)].map(name => h('option', {textContent: name})));
  $('#source').onchange = e => changeSource(e.target.value);
  $('#led-save').onclick = () => saveLed(false);
  $('#led-group').onclick = () => saveLed(true);
  $('#led-test').onclick = () => testLed(false);
  $('#led-both').onclick = () => testLed(true);
  return renderLeds;
}
