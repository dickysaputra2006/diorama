function paragraph(className, text) {
  const element = document.createElement('p');
  element.className = className;
  element.textContent = text;
  return element;
}

function list(items) {
  const element = document.createElement('ul');
  element.className = 'panel__list';
  for (const entry of items) {
    const item = document.createElement('li');
    item.textContent = entry;
    element.append(item);
  }
  return element;
}

function groupBy(items, keyOf) {
  const groups = new Map();
  for (const item of items) {
    const key = keyOf(item);
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(item);
  }
  return groups;
}

function buildReferences(references) {
  if (!Array.isArray(references)) {
    return [paragraph('panel__text', 'Daftar foto referensi gagal dimuat.')];
  }

  const nodes = [paragraph('panel__text', `Model 3D dibuat berdasarkan ${references.length} foto referensi.`)];
  if (references.some(({ lisensi }) => /^hak cipta\b/i.test(lisensi))) {
    nodes.push(paragraph('panel__note', 'Foto berhak cipta hanya dipakai sebagai acuan bentuk dan tidak ditampilkan.'));
  }

  const details = document.createElement('details');
  details.className = 'panel__references';
  const summary = document.createElement('summary');
  summary.textContent = `Lihat daftar foto referensi (${references.length})`;
  details.append(summary);

  for (const [objek, photos] of groupBy(references, ({ objek }) => objek)) {
    const heading = document.createElement('h3');
    heading.className = 'panel__label';
    heading.textContent = objek;
    const items = list([]);
    const rows = groupBy(photos, ({ pembuat, situs, lisensi }) =>
      JSON.stringify([pembuat, situs, lisensi]));

    for (const sources of rows.values()) {
      const { pembuat, situs, lisensi } = sources[0];
      const item = document.createElement('li');
      item.textContent = `${pembuat} · ${situs} · ${lisensi} · `;
      sources.forEach(({ url }, index) => {
        const link = document.createElement('a');
        const label = sources.length > 1 ? `Buka sumber ${index + 1}` : 'Buka sumber';
        link.textContent = index === 0 ? label : String(index + 1);
        link.setAttribute('aria-label', label);
        link.href = url;
        link.target = '_blank';
        link.rel = 'noopener';
        if (index > 0) item.append(' · ');
        item.append(link);
      });
      items.append(item);
    }
    details.append(heading, items);
  }
  nodes.push(details);
  return nodes;
}

function buildBody(content) {
  const nodes = [];
  if (content.summary) nodes.push(paragraph('panel__text', content.summary));
  if (content.filosofi) {
    nodes.push(paragraph('panel__label', 'Filosofi'), paragraph('panel__text', content.filosofi));
  }
  if (content.points?.length) nodes.push(list(content.points));
  if (content.jenis?.length) nodes.push(paragraph('panel__label', 'Jenis'), list(content.jenis));
  if (content.catatan) nodes.push(paragraph('panel__note', content.catatan));
  for (const group of content.groups ?? []) {
    if (group.title) nodes.push(paragraph('panel__label', group.title));
    if (group.id === 'referensi-visual') nodes.push(...buildReferences(content.references));
    if (group.items?.length) nodes.push(list(group.items));
  }
  if (content.source) nodes.push(paragraph('panel__source', `Sumber: ${content.source}`));
  return nodes;
}

export function createPanel({ gallery, modalOpen, mobile, onClose }) {
  const panel = document.querySelector('#panel');
  const workspace = panel.parentElement;
  const title = document.querySelector('#panel-title');
  const contentRegion = document.querySelector('#panel-content');
  const body = document.querySelector('#panel-body');
  const handle = document.querySelector('#sheet-handle');
  const back = document.querySelector('#panel-back');
  let trigger = null;
  let drag = null;
  let ignoreClick = false;

  function position(value) {
    panel.dataset.position = value;
    const expanded = value === 'expanded';
    contentRegion.hidden = !expanded;
    handle.setAttribute('aria-expanded', String(expanded));
    handle.textContent = expanded ? '▼ Kecilkan' : '▲ Baca';
  }

  function show(content, source) {
    trigger = source;
    title.textContent = content.title;
    body.replaceChildren(...buildBody(content));
    gallery.render(content.photos);
    back.hidden = !content.hotspotId;
    position('expanded');
    if (!panel.open) panel.show();
    workspace.toggleAttribute('data-panel-open', true);
    contentRegion.scrollTop = 0;
    trigger?.focus({ preventScroll: true });
  }

  function hide(restoreFocus = false) {
    if (!panel.open) return;
    panel.close();
    workspace.toggleAttribute('data-panel-open', false);
    if (restoreFocus) trigger?.focus({ preventScroll: true });
    trigger = null;
    onClose();
  }

  handle.addEventListener('click', () => {
    if (ignoreClick) return;
    position(panel.dataset.position === 'peek' ? 'expanded' : 'peek');
  });
  handle.addEventListener('pointerdown', (event) => {
    drag = event.clientY;
    ignoreClick = false;
    handle.setPointerCapture(event.pointerId);
  });
  handle.addEventListener('pointercancel', () => { drag = null; });
  handle.addEventListener('pointerup', (event) => {
    if (drag === null) return;
    const distance = event.clientY - drag;
    drag = null;
    if (Math.abs(distance) < 24) return;
    ignoreClick = true;
    setTimeout(() => { ignoreClick = false; }, 0);
    if (distance < 0) position('expanded');
    else if (panel.dataset.position === 'expanded') position('peek');
    else if (back.hidden) hide(true);
  });

  document.querySelector('#panel-close').addEventListener('click', () => hide(true));
  back.addEventListener('click', () => hide(true));
  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && !modalOpen()) hide(true);
  });
  mobile.addEventListener('change', () => position('expanded'));

  return { show, hide, minimize: () => position('peek') };
}
