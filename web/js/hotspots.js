const NORMAL_DEFAULT = '0m 1m 0m';
const MARKER_GAP = 24;
const MARKER_STEP = 8;
const FOCUSED_MARKER_GAP = 44;

export function createHotspotLayer(viewer, panel, showPanel) {
  const entries = [];
  let frame = 0;

  function separateMarkers() {
    frame = 0;
    if (!viewer.loaded) return;
    const { theta, phi } = viewer.getCameraOrbit();
    const direction = [Math.sin(theta) * Math.sin(phi), Math.cos(phi), Math.cos(theta) * Math.sin(phi)];
    const top = viewer.parentElement.getBoundingClientRect().top;
    const sheet = panel.open ? panel.getBoundingClientRect() : null;
    const points = entries.filter(({ element }) => !element.hidden).map((entry) => {
      const rect = entry.element.getBoundingClientRect();
      return {
        entry,
        rect,
        selected: entry.element.getAttribute('aria-pressed') === 'true',
        x: rect.left + rect.width / 2,
        y: rect.top + rect.height / 2 - entry.offset,
        room: Math.max(0, rect.top - entry.offset - top),
        depth: entry.position.reduce((sum, coordinate, i) => sum + coordinate * direction[i], 0),
      };
    }).sort((first, second) => Number(second.selected) - Number(first.selected) || second.depth - first.depth);

    const placed = [];
    for (const { entry, rect, selected, x, y, room } of points) {
      let shift = 0;
      while (shift + MARKER_STEP <= room &&
             placed.some((point) => Math.hypot(point.x - x, point.y - y + shift) <
               (point.selected ? FOCUSED_MARKER_GAP : MARKER_GAP))) {
        shift += MARKER_STEP;
      }
      const placedTop = rect.top - entry.offset - shift;
      const covered = sheet && rect.left < sheet.right && rect.right > sheet.left &&
        placedTop < sheet.bottom && placedTop + rect.height > sheet.top;
      entry.element.toggleAttribute('data-covered', Boolean(covered));
      if (entry.offset !== -shift) {
        entry.offset = -shift;
        entry.element.style.setProperty('--marker-offset', `${entry.offset}px`);
      }
      if (!covered) placed.push({ x, y: y - shift, selected });
    }
  }

  function queueSeparation() {
    if (frame) return;
    // camera-change datang sebelum model-viewer memindahkan titik, jadi ukur satu frame kemudian.
    frame = requestAnimationFrame(() => {
      frame = requestAnimationFrame(separateMarkers);
    });
  }

  viewer.addEventListener('load', queueSeparation);
  viewer.addEventListener('camera-change', queueSeparation);
  viewer.addEventListener('transitionend', queueSeparation);
  const observer = new ResizeObserver(queueSeparation);
  observer.observe(viewer);
  observer.observe(panel);

  function hasRequiredData(hotspot) {
    if (hotspot === null || typeof hotspot !== 'object') {
      return false;
    }
    const fields = ['id', 'title', 'body', 'position'];
    return fields.every((field) => typeof hotspot[field] === 'string' && hotspot[field].trim() !== '');
  }

  function createButton(hotspot) {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'hotspot';
    button.slot = `hotspot-${hotspot.id}`;
    button.dataset.position = hotspot.position;
    button.dataset.normal = hotspot.normal || NORMAL_DEFAULT;
    button.setAttribute('aria-label', hotspot.title);
    button.setAttribute('aria-pressed', 'false');
    const label = document.createElement('span');
    label.className = 'hotspot__label';
    label.textContent = hotspot.title;
    label.setAttribute('aria-hidden', 'true');
    button.append(label);
    button.addEventListener('click', () => {
      clearSelection();
      button.setAttribute('aria-pressed', 'true');
      queueSeparation();
      showPanel({
        hotspotId: hotspot.id,
        title: hotspot.title,
        summary: hotspot.body,
        jenis: hotspot.jenis,
        catatan: hotspot.catatan,
        source: hotspot.source,
      }, button);
    });
    return button;
  }

  function render(hotspots) {
    const fragment = document.createDocumentFragment();
    hotspots.forEach((hotspot) => {
      if (!hasRequiredData(hotspot)) {
        const label = hotspot && typeof hotspot.id === 'string' ? hotspot.id : '(tanpa id)';
        console.warn(`Hotspot tidak dirender, data id/title/body/position kurang: ${label}`);
        return;
      }
      const element = createButton(hotspot);
      const position = hotspot.position.trim().split(/\s+/).map((value) => Number.parseFloat(value));
      entries.push({ id: hotspot.id, element, position, offset: 0 });
      fragment.append(element);
    });
    viewer.append(fragment);
  }

  function filterByHotspotIds(ids) {
    clearSelection();
    const visible = Array.isArray(ids) ? new Set(ids) : null;
    viewer.toggleAttribute('data-overview', visible === null);
    entries.forEach((entry) => {
      entry.element.hidden = visible !== null && !visible.has(entry.id);
      if (entry.element.hidden && entry.offset !== 0) {
        entry.offset = 0;
        entry.element.style.removeProperty('--marker-offset');
      }
    });
    queueSeparation();
  }

  function clearSelection() {
    entries.forEach(({ element }) => element.setAttribute('aria-pressed', 'false'));
  }

  return { render, filterByHotspotIds, clearSelection };
}
