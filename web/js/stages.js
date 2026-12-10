const SEMUA_ID = 'semua';
const SEMUA_LABEL = 'Semua';
const SEMUA_TITLE = 'Tampilkan semua hotspot';

export function createStageNav({ container, viewer, filterHotspots, showPanel, hidePanel, toOrbit }) {
  const stages = new Map();
  const buttons = new Map();
  const defaultOrbit = viewer.getAttribute('camera-orbit');
  const defaultTarget = viewer.getAttribute('camera-target');

  function setPressed(activeId) {
    buttons.forEach((button, id) => {
      button.setAttribute('aria-pressed', id === activeId ? 'true' : 'false');
    });
  }

  function moveCamera(orbit, target) {
    viewer.setAttribute('camera-orbit', toOrbit(orbit));
    viewer.setAttribute('camera-target', target);
  }

  function addButton(id, label, title) {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'stage-nav__button';
    button.textContent = label;
    button.title = title;
    button.setAttribute('aria-pressed', 'false');
    button.addEventListener('click', () => select(id));
    container.append(button);
    buttons.set(id, button);
  }

  function selectAll() {
    setPressed(SEMUA_ID);
    filterHotspots(null);
    moveCamera(defaultOrbit, defaultTarget);
    hidePanel();
  }

  function select(id) {
    if (id === SEMUA_ID) {
      selectAll();
      return;
    }
    const stage = stages.get(id);
    if (stage === undefined) {
      return;
    }
    setPressed(id);
    filterHotspots(stage.hotspots);
    moveCamera(stage.cameraOrbit, stage.cameraTarget);
    showPanel({
      title: stage.title,
      summary: stage.summary,
      filosofi: stage.filosofi,
      points: stage.points,
    });
  }

  function render(list) {
    [...list]
      .sort((first, second) => (first.order ?? 0) - (second.order ?? 0))
      .forEach((stage) => {
        stages.set(stage.id, stage);
        addButton(stage.id, stage.label || stage.title, stage.title);
      });
    addButton(SEMUA_ID, SEMUA_LABEL, SEMUA_TITLE);
    setPressed(SEMUA_ID);
  }

  return { render, selectAll };
}
