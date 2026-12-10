const NORMAL_DEFAULT = '0m 1m 0m';

export function createHotspotLayer(viewer, showPanel) {
  const entries = [];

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
      entries.push({ id: hotspot.id, element });
      fragment.append(element);
    });
    viewer.append(fragment);
  }

  function filterByHotspotIds(ids) {
    clearSelection();
    const visible = Array.isArray(ids) ? new Set(ids) : null;
    entries.forEach((entry) => {
      entry.element.hidden = visible !== null && !visible.has(entry.id);
    });
  }

  function clearSelection() {
    entries.forEach(({ element }) => element.setAttribute('aria-pressed', 'false'));
  }

  return { render, filterByHotspotIds, clearSelection };
}
