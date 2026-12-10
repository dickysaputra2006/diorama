const narrow = matchMedia('(max-width: 767px)');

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
    if (group.title && group.items?.length) {
      nodes.push(paragraph('panel__label', group.title), list(group.items));
    }
  }
  if (content.source) nodes.push(paragraph('panel__source', `Sumber: ${content.source}`));
  return nodes;
}

export function createPanel({ gallery, modalOpen, onClose }) {
  const panel = document.querySelector('#panel');
  const title = document.querySelector('#panel-title');
  const contentRegion = document.querySelector('#panel-content');
  const body = document.querySelector('#panel-body');
  const handle = document.querySelector('#sheet-handle');
  let trigger = null;
  let drag = null;
  let ignoreClick = false;

  function position(value) {
    panel.dataset.position = value;
    const expanded = value === 'expanded';
    contentRegion.hidden = !expanded;
    handle.setAttribute('aria-expanded', String(expanded));
    handle.setAttribute('aria-label', expanded ? 'Ciutkan panel' : 'Perluas panel');
  }

  function show(content, source) {
    trigger = source;
    title.textContent = content.title;
    body.replaceChildren(...buildBody(content));
    gallery.render(content.photos);
    position(narrow.matches && !content.photos && !content.hotspotId && !content.groups ? 'peek' : 'expanded');
    if (!panel.open) panel.show();
    contentRegion.scrollTop = 0;
    trigger?.focus({ preventScroll: true });
  }

  function hide(restoreFocus = false) {
    if (!panel.open) return;
    panel.close();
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
    else hide(true);
  });

  document.querySelector('#panel-close').addEventListener('click', () => hide(true));
  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && !modalOpen()) hide(true);
  });
  document.addEventListener('pointerdown', (event) => {
    if (!modalOpen() && !event.target.closest('#panel, .hotspot, .header-actions, .tour, .viewer-tools')) {
      hide(panel.contains(document.activeElement));
    }
  });
  narrow.addEventListener('change', () => position('expanded'));

  return { show, hide };
}
