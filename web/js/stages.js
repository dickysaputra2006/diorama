const LABELS = ['Pendahuluan', 'Persiapan', 'Pembukaan', 'Sarana Sakral', 'Tulang', 'Manganjan', 'Sandung', 'Penutupan'];
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
const RAD_TO_DEG = 180 / Math.PI;

export function createStageNav({ container, viewer, mobile, filterHotspots, showPanel, hidePanel }) {
  const previous = document.querySelector('#previous-stage');
  const next = document.querySelector('#next-stage');
  const count = document.querySelector('#stage-count');
  const reset = document.querySelector('#reset');
  const timeline = container.parentElement;
  let stages = [];
  let all;
  let buttons = [];
  let active = -1;
  let cameraRevision = false;
  let hotspotFocus;

  function updateFades() {
    const left = container.scrollLeft;
    timeline.toggleAttribute('data-fade-left', left > 1);
    timeline.toggleAttribute('data-fade-right', container.scrollWidth - container.clientWidth - left > 1);
  }

  function applyCamera(orbit, target, fov, immediate = false) {
    // Reapply the preset even if user gestures changed only the live camera.
    cameraRevision = !cameraRevision;
    const space = cameraRevision ? ' ' : '';
    viewer.cameraOrbit = orbit + space;
    viewer.cameraTarget = target + space;
    viewer.fieldOfView = fov + space;
    if (immediate || reducedMotion.matches) viewer.jumpCameraToGoal();
  }

  function moveCamera(immediate = false, zoom) {
    const stage = stages[active] ?? all;
    if (!stage) return;
    const orbit = mobile.matches
      ? stage.mobileCameraOrbit ?? stage.cameraOrbit.replace(/([\d.]+)m$/, (_, radius) => `${Math.round(Number(radius) * 1.7)}m`)
      : stage.cameraOrbit;
    const target = mobile.matches ? stage.mobileCameraTarget ?? stage.cameraTarget : stage.cameraTarget;
    applyCamera(zoom ? orbit.replace(/[^ ]+$/, `${zoom.radius}m`) : orbit,
      target, zoom?.fov ?? '30deg', immediate);
  }

  function focusHotspot(position, orbit, panel) {
    if (!viewer.loaded) return;
    const { theta, phi } = orbit;
    const fov = viewer.getFieldOfView();
    const maxFov = viewer.getMaximumFieldOfView();
    // The viewer scales its FOV for the viewport aspect ratio.
    const baseFov = 2 * RAD_TO_DEG * Math.atan(
      Math.tan(fov / RAD_TO_DEG / 2) * Math.tan(Math.PI / 12) / Math.tan(maxFov / RAD_TO_DEG / 2),
    );
    hotspotFocus = {
      position,
      panel,
      zoom: hotspotFocus?.zoom ?? { radius: orbit.radius, fov: `${baseFov}deg` },
    };
    const radius = Math.max(10, Math.min(12, orbit.radius));
    const point = position.trim().split(/\s+/).map(Number.parseFloat);
    if (mobile.matches) {
      const rect = viewer.getBoundingClientRect();
      const markerY = Math.min(innerHeight * 0.48, panel.getBoundingClientRect().top - 28);
      const fraction = Math.max(0, (rect.top + rect.height / 2 - markerY) / (rect.height / 2));
      const offset = fraction * radius * Math.tan(fov / RAD_TO_DEG / 2);
      // Translate the orbit along the camera's up vector to place the marker above the sheet.
      const up = [-Math.sin(theta) * Math.cos(phi), Math.sin(phi), -Math.cos(theta) * Math.cos(phi)];
      up.forEach((axis, i) => { point[i] -= axis * offset; });
    }
    applyCamera(`${theta * RAD_TO_DEG}deg ${phi * RAD_TO_DEG}deg ${radius}m`,
      point.map((value) => `${value}m`).join(' '), `${baseFov}deg`);
  }

  function restoreHotspot() {
    if (!hotspotFocus) return;
    const { zoom } = hotspotFocus;
    hotspotFocus = undefined;
    moveCamera(false, mobile.matches ? zoom : undefined);
  }

  function centerChip(button) {
    const area = container.getBoundingClientRect();
    const chip = button.getBoundingClientRect();
    container.scrollBy({
      left: (chip.left + chip.right - area.left - area.right) / 2,
      behavior: 'instant',
    });
  }

  function select(index, trigger, initial = false) {
    hotspotFocus = undefined;
    active = index;
    const stage = stages[index];
    const stageCount = stages.length - 2;
    buttons.forEach((button, position) => button.setAttribute('aria-pressed', String(position === index)));
    previous.disabled = index === 0;
    next.disabled = index === stageCount;
    count.value = index > stageCount ? 'Lihat semua titik' : index === 0 ? 'Pendahuluan' : `Tahap ${index} dari ${stageCount}`;
    filterHotspots(stage === all ? null : stage.hotspots);
    if (stage === all) hidePanel();
    else showPanel(stage, trigger);
    moveCamera(initial);
    centerChip(buttons[index]);
    updateFades();
  }

  function render(list) {
    stages = [...list].sort((first, second) => first.order - second.order);
    all = stages.find(({ id }) => id === 'semua');
    buttons = stages.map((stage, index) => {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'stage-nav__button';
      button.textContent = stage === all ? stage.label : LABELS[stage.order];
      button.title = stage.title;
      button.addEventListener('click', () => select(index, button));
      return button;
    });
    container.replaceChildren(...buttons);
    reset.disabled = false;
    select(stages.length - 1, null, true);
  }

  previous.addEventListener('click', () => select(active - 1, previous));
  next.addEventListener('click', () => select(active === stages.length - 1 ? 0 : active + 1, next));
  reset.addEventListener('click', () => {
    if (hotspotFocus) hidePanel();
    moveCamera(true);
  });
  container.addEventListener('scroll', updateFades, { passive: true });
  new ResizeObserver(updateFades).observe(container);
  function updateHotspotFraming() {
    if (!hotspotFocus) return;
    const { position, panel } = hotspotFocus;
    focusHotspot(position, viewer.getCameraOrbit(), panel);
  }

  new ResizeObserver(() => {
    if (mobile.matches && hotspotFocus) requestAnimationFrame(updateHotspotFraming);
  }).observe(viewer);
  mobile.addEventListener('change', () => {
    if (hotspotFocus) updateHotspotFraming();
    else moveCamera(true);
    if (buttons[active]) centerChip(buttons[active]);
  });

  return { render, focusHotspot, restoreHotspot };
}
