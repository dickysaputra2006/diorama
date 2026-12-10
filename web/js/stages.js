const LABELS = ['Pendahuluan', 'Persiapan', 'Pembukaan', 'Sarana Sakral', 'Tulang', 'Manganjan', 'Sandung', 'Penutupan'];
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
const RAD_TO_DEG = 180 / Math.PI;
const DEFAULT_FOV = 30;
// Batas objek dalam meter, dari mesh GLB setelah transformasi node.
const SANDUNG = [[-1.5, 0, -13.7], [1.5, 4.201, -10.3]];
const OBJECT_BOUNDS = {
  sandung: SANDUNG,
  'sandung-atap': SANDUNG,
  sapundu: [[-4.844, 0, -12.327], [2.881, 3.493, -9.37]],
  'balai-upacara': [[-16.1, 0, -6], [-5.9, 4.2, 6]],
};

function dot(a, b) {
  return a.reduce((sum, value, i) => sum + value * b[i], 0);
}

function fitObject(bounds, marker, theta, phi, radius, aspect, top, bottom, halfFov) {
  const [min, max] = bounds;
  const center = min.map((value, i) => (value + max[i]) / 2);
  const right = [Math.cos(theta), 0, -Math.sin(theta)];
  const up = [-Math.sin(theta) * Math.cos(phi), Math.sin(phi), -Math.cos(theta) * Math.cos(phi)];
  const outward = [Math.sin(theta) * Math.sin(phi), Math.cos(phi), Math.cos(theta) * Math.sin(phi)];
  const relative = marker.map((value, i) => value - center[i]);
  const points = [relative];
  for (const x of [min[0], max[0]]) {
    for (const y of [min[1], max[1]]) {
      for (const z of [min[2], max[2]]) {
        points.push([x - center[0], y - center[1], z - center[2]]);
      }
    }
  }

  const corners = points.map((point) => ({
    x: dot(point, right), y: dot(point, up), distance: radius - dot(point, outward),
  }));
  // Setiap sudut membatasi FOV dan rentang pergeseran vertikal kamera.
  for (const corner of corners) {
    halfFov = Math.max(halfFov, Math.abs(corner.x) / (corner.distance * aspect * 0.88));
    for (const other of corners) {
      const span = top * corner.distance - bottom * other.distance;
      if (span > 0) halfFov = Math.max(halfFov, (corner.y - other.y) / span);
    }
  }
  const lowest = Math.max(...corners.map(({ y, distance }) => bottom * halfFov * distance - y));
  const highest = Math.min(...corners.map(({ y, distance }) => top * halfFov * distance - y));
  const offset = Math.min(highest, Math.max(lowest, (top + bottom) / 2 * radius * halfFov));
  const target = center.map((value, i) => value - up[i] * offset);
  return { target, halfFov };
}

export function createStageNav({ container, viewer, mobile, filterHotspots, showPanel, hidePanel }) {
  const previous = document.querySelector('#previous-stage');
  const next = document.querySelector('#next-stage');
  const count = document.querySelector('#stage-count');
  const reset = document.querySelector('#reset');
  const timeline = container.parentElement;
  const panel = document.querySelector('#panel');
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
    viewer.maxFieldOfView = `${DEFAULT_FOV}deg`;
    applyCamera(zoom ? orbit.replace(/[^ ]+$/, `${zoom.radius}m`) : orbit,
      target, `${zoom?.fov ?? DEFAULT_FOV}deg`, immediate);
  }

  function focusHotspot(id, position, orbit) {
    if (!viewer.loaded) return;
    const maxFov = Number.parseFloat(viewer.maxFieldOfView);
    const zoom = hotspotFocus?.zoom ?? {
      radius: orbit.radius,
      fov: 2 * RAD_TO_DEG * Math.atan(
        Math.tan(viewer.getFieldOfView() / RAD_TO_DEG / 2) *
        Math.tan(maxFov / RAD_TO_DEG / 2) / Math.tan(viewer.getMaximumFieldOfView() / RAD_TO_DEG / 2),
      ),
    };
    hotspotFocus = { id, position, zoom };
    const bounds = OBJECT_BOUNDS[id];
    const { theta } = orbit;
    const phi = bounds ? Math.min(orbit.phi, 60 / RAD_TO_DEG) : orbit.phi;
    const radius = Math.min(zoom.radius, id === 'balai-upacara' ? 14 : 12);
    const rect = viewer.getBoundingClientRect();
    const cutoff = mobile.matches ? Math.min(rect.bottom, panel.getBoundingClientRect().top) : rect.bottom;
    const aspect = rect.width / rect.height;
    const aspectScale = Math.max(1, viewer.getIdealAspect() / aspect);
    let halfFov = Math.tan(zoom.fov / RAD_TO_DEG / 2) * aspectScale;
    let target = position.trim().split(/\s+/).map(Number.parseFloat);

    if (bounds) {
      const margin = Math.min(24, (cutoff - rect.top) * 0.2);
      const top = 1 - 2 * margin / rect.height;
      const bottom = 1 - 2 * (cutoff - rect.top - margin) / rect.height;
      ({ target, halfFov } = fitObject(bounds, target, theta, phi, radius, aspect, top, bottom, halfFov));
    } else if (mobile.matches) {
      const markerY = Math.min(innerHeight * 0.48, cutoff - 28);
      const fraction = Math.max(0, (rect.top + rect.height / 2 - markerY) / (rect.height / 2));
      const offset = fraction * radius * halfFov;
      const up = [-Math.sin(theta) * Math.cos(phi), Math.sin(phi), -Math.cos(theta) * Math.cos(phi)];
      target = target.map((value, i) => value - up[i] * offset);
    }
    const fov = 2 * RAD_TO_DEG * Math.atan(halfFov / aspectScale);
    viewer.maxFieldOfView = `${Math.max(DEFAULT_FOV, fov)}deg`;
    applyCamera(`${theta * RAD_TO_DEG}deg ${phi * RAD_TO_DEG}deg ${radius}m`,
      target.map((value) => `${value}m`).join(' '), `${fov}deg`);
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
    // Semua berada di luar tur: Sebelumnya nonaktif dan Berikutnya membuka Pendahuluan.
    previous.disabled = stage === all || index === 0;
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
  new ResizeObserver(() => {
    if (buttons[active]) centerChip(buttons[active]);
    updateFades();
  }).observe(container);

  function updateHotspotFraming() {
    if (!hotspotFocus) return;
    const { id, position } = hotspotFocus;
    focusHotspot(id, position, viewer.getCameraOrbit());
  }

  const resize = new ResizeObserver(() => {
    if (hotspotFocus) requestAnimationFrame(updateHotspotFraming);
  });
  resize.observe(viewer);
  resize.observe(panel);
  mobile.addEventListener('change', () => {
    if (hotspotFocus) updateHotspotFraming();
    else moveCamera(true);
    if (buttons[active]) centerChip(buttons[active]);
  });

  return { render, focusHotspot, restoreHotspot };
}
