function drawBoard(art, board, lampName, selectLamp) {
  if (!board.art) {
    drawList(art, board, lampName, selectLamp);
    return;
  }
  art.classList.remove('list');
  art.setAttribute('viewBox', '0 0 480 480');
  art.replaceChildren(svg('image', {href: board.art, width: 480, height: 480}));
  for (const i of board.lamps) {
    const [x, y, u, v, label] = board.layout[i], group = svg('g', {class: 'lamp', 'data-lamp': i});
    if (i <= 11) {
      const side = u > x ? 1 : -1, end = u - side * 52;
      const d = i < 0 ? `M${x} ${y}H${end}` : i === 11 ? `M${x} ${y}h${side * 17}L${x + side * 40} ${v}H${end}` :
        `M${x} ${y}h${side * 32}L${end - side * 14} ${v}H${end}`;
      group.append(svg('path', {d}), svg('rect', {class: 'tag', x: u - 52, y: v - 16, width: 104, height: 32, rx: 8}));
    }
    const text = svg('text', {x: u, y: v});
    text.textContent = label;
    const [w, t] = i === 10 ? [20, 6] : i <= 11 ? [6, 6] :
      i < 14 ? [4, 8] : i < 17 ? [9, 4] : [6, 6];
    if (i >= 12) {
      const [cx, cy, width, height] = i < 14 ? [130, y, 54, 30] :
        i < 17 ? [x, 370, 41, 45] : [x, y, 29, 20];
      group.append(svg('rect', {x: cx-width/2, y: cy-height/2, width, height, fill:'transparent'}));
    }
    group.setAttribute('aria-label', lampName(i));
    group.setAttribute('role', 'button');
    group.setAttribute('tabindex', '0');
    const title = svg('title', {});
    title.textContent = lampName(i);
    group.append(title);
    group.addEventListener('keydown', e => {
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        selectLamp(i);
      }
    });
    group.append(text, svg('rect', {class: 'hole', x: x - w - 2, y: y - t - 2, width: 2 * w + 4, height: 2 * t + 4, rx: t + 2}),
      svg('rect', {class: 'bulb', x: x - w + 1, y: y - t + 1, width: 2 * w - 2, height: 2 * t - 2, rx: t - 1}));
    group.addEventListener('click', () => selectLamp(i));
    art.append(group);
  }
}

function drawList(art, board, lampName, selectLamp) {
  const rows = board.lamps.length, height = Math.max(480, 28 + rows * 36);
  art.classList.add('list');
  art.setAttribute('viewBox', `0 0 480 ${height}`);
  art.replaceChildren();
  board.lamps.forEach((i, row) => {
    const y = 28 + row * 36, group = svg('g', {class: 'lamp', 'data-lamp': i});
    group.setAttribute('aria-label', lampName(i));
    group.setAttribute('role', 'button');
    group.setAttribute('tabindex', '0');
    const title = svg('title', {});
    title.textContent = lampName(i);
    const text = svg('text', {x: 56, y, 'text-anchor': 'start'});
    text.textContent = lampName(i);
    group.append(title, svg('rect', {class: 'hole', x: 18, y: y - 10, width: 20, height: 20, rx: 10}),
      svg('rect', {class: 'bulb', x: 21, y: y - 7, width: 14, height: 14, rx: 7}), text);
    group.addEventListener('click', () => selectLamp(i));
    group.addEventListener('keydown', e => {
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        selectLamp(i);
      }
    });
    art.append(group);
  });
}
