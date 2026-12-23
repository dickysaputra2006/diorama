const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
const RAD_TO_DEG = 180 / Math.PI;
const DEFAULT_FOV = 30;
const CLOSEUP_FOV = 18;
const MIN_RADIUS = 10;
const MAX_RADIUS = 54;
// Sama dengan batas target di kontrol.js supaya WASD tidak menyentak kamera.
const TARGET_MIN_Y = 0.3;
const TARGET_LIMIT = 16;
const LIMIT_TOLERANCE = 0.01;
const SLIDE_STEP = 0.25;
const SANDUNG = { min: [-1.5, 0, -13.7], max: [1.5, 4.201, -10.3], theta: 28, phi: 72 };
// Batas objek dalam meter dari mesh GLB, dan sudut (derajat) yang bebas halangan.
// Objek di dalam Balai dilihat hampir mendatar dari sisi terbuka (+X), di bawah tepi atap.
const VIEWS = {
  'balai-upacara': { min: [-16.1, 0, -6], max: [-5.9, 4.2, 6], theta: 50, phi: 74 },
  basir: { min: [-8.9, 0.8, -2.3], max: [-7.9, 2.14, -1.63], theta: 112, phi: 83 },
  garantung: { min: [-11.52, 0.8, 2.89], max: [-7.41, 2.2, 3.48], theta: 75, phi: 84 },
  'wadah-tulang': { min: [-8.88, 0.8, -3.67], max: [-7.92, 1.31, -3.13], theta: 112, phi: 80 },
  'sangkai-raya': { min: [-3.26, 0, -3.26], max: [3.26, 9.98, 3.26], theta: 30, phi: 72 },
  sapundu: { min: [-4.844, 0, -12.327], max: [2.881, 3.493, -9.37], theta: 38, phi: 72 },
  manganjan: { min: [-4.36, 0, -4.2], max: [4.32, 1.75, 4.18], theta: 45, phi: 70 },
  'hewan-kurban': { min: [2.78, 0, -9.5], max: [5.32, 1.64, -7.2], theta: 150, phi: 74 },
  sandung: SANDUNG,
  'sandung-atap': SANDUNG,
};

function dot(a, b) {
  return a.reduce((sum, value, i) => sum + value * b[i], 0);
}

function halfTangent(degrees) {
  return Math.tan(degrees / RAD_TO_DEG / 2);
}

function toFov(halfFov) {
  return 2 * RAD_TO_DEG * Math.atan(halfFov);
}

function outwardFrom(theta, phi) {
  return [Math.sin(theta) * Math.sin(phi), Math.cos(phi), Math.cos(theta) * Math.sin(phi)];
}

function toMeters(point) {
  return point.map((value) => `${value}m`).join(' ');
}

function withinLimits([x, y, z], reach = TARGET_LIMIT) {
  return y >= TARGET_MIN_Y - LIMIT_TOLERANCE && Math.hypot(x, z) <= reach + LIMIT_TOLERANCE;
}

// Menggeser target ke arah kamera di garis pandang tidak mengubah gambar, jadi itu dicoba dulu.
function keepInside(target, outward, radius, reach = TARGET_LIMIT) {
  const slideBy = (slide) => target.map((value, i) => value + outward[i] * slide);
  let slide = 0;
  while (!withinLimits(slideBy(slide), reach) && radius - slide > MIN_RADIUS) {
    slide = Math.min(slide + SLIDE_STEP, radius - MIN_RADIUS);
  }
  const [x, y, z] = slideBy(slide);
  const scale = Math.min(1, reach / Math.hypot(x, z));
  return { target: [x * scale, Math.max(y, TARGET_MIN_Y), z * scale], radius: radius - slide };
}

function fitObject({ min, max }, marker, theta, phi, radius, aspect, top, bottom, halfFov) {
  const center = min.map((value, i) => (value + max[i]) / 2);
  const right = [Math.cos(theta), 0, -Math.sin(theta)];
  const up = [-Math.sin(theta) * Math.cos(phi), Math.sin(phi), -Math.cos(theta) * Math.cos(phi)];
  const outward = outwardFrom(theta, phi);
  const points = [marker.map((value, i) => value - center[i])];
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

export function createCamera(viewer, panel, mobile) {
  let frame = 0;
  let revision = false;
  let goal = null;
  let saved = null;
  let focused = null;

  function move({ orbit, target, fov }, immediate = false) {
    // Reapply the preset even if user gestures changed only the live camera.
    revision = !revision;
    const space = revision ? ' ' : '';
    goal = { orbit: orbit.trim() + space, target: target.trim() + space, fov: fov.trim() + space };
    cancelAnimationFrame(frame);
    // model-viewer melompat ke tujuan saat kanvas berubah ukuran, jadi tunggu panel selesai ditata.
    frame = requestAnimationFrame(() => {
      frame = requestAnimationFrame(() => {
        frame = 0;
        viewer.cameraOrbit = goal.orbit;
        viewer.cameraTarget = goal.target;
        viewer.fieldOfView = goal.fov;
        if (immediate || reducedMotion.matches) viewer.jumpCameraToGoal();
      });
    });
  }

  function untouched() {
    return goal !== null &&
      (frame !== 0 || (viewer.cameraOrbit === goal.orbit && viewer.cameraTarget === goal.target));
  }

  function currentView() {
    if (untouched()) return goal;
    const { theta, phi, radius } = viewer.getCameraOrbit();
    const { x, y, z } = viewer.getCameraTarget();
    // FOV disimpan sebelum penyesuaian aspek supaya tetap tepat saat lebar kanvas berubah.
    const scale = halfTangent(viewer.getMaximumFieldOfView()) / halfTangent(DEFAULT_FOV);
    const fov = toFov(halfTangent(viewer.getFieldOfView()) / scale);
    return { orbit: `${theta}rad ${phi}rad ${radius}m`, target: toMeters([x, y, z]), fov: `${fov}deg` };
  }

  function hotspotView({ id, position }) {
    const view = VIEWS[id];
    const theta = view.theta / RAD_TO_DEG;
    const phi = view.phi / RAD_TO_DEG;
    const rect = viewer.getBoundingClientRect();
    const cutoff = mobile.matches ? Math.min(rect.bottom, panel.getBoundingClientRect().top) : rect.bottom;
    const aspect = rect.width / rect.height;
    const aspectScale = Math.max(1, viewer.getIdealAspect() / aspect);
    const margin = Math.min(24, (cutoff - rect.top) * 0.2);
    const top = 1 - 2 * margin / rect.height;
    const bottom = 1 - 2 * (cutoff - rect.top - margin) / rect.height;
    const marker = position.trim().split(/\s+/).map(Number.parseFloat);
    const closest = halfTangent(CLOSEUP_FOV) * aspectScale;
    const widest = halfTangent(DEFAULT_FOV) * aspectScale;

    let radius = MIN_RADIUS;
    let fit = fitObject(view, marker, theta, phi, radius, aspect, top, bottom, closest);
    while (fit.halfFov > widest && radius < MAX_RADIUS) {
      radius += 1;
      fit = fitObject(view, marker, theta, phi, radius, aspect, top, bottom, closest);
    }
    // Bingkai objek besar di layar pendek boleh melewati radius arena, asal tetap di atas tanah.
    const inside = keepInside(fit.target, outwardFrom(theta, phi), radius, Infinity);
    return {
      orbit: `${view.theta}deg ${view.phi}deg ${inside.radius}m`,
      target: toMeters(inside.target),
      fov: `${Math.min(DEFAULT_FOV, toFov(fit.halfFov / aspectScale))}deg`,
    };
  }

  function focus(id, position) {
    if (!viewer.loaded || !VIEWS[id]) return;
    saved ??= currentView();
    focused = { id, position };
    move(hotspotView(focused));
  }

  function release() {
    saved = null;
    focused = null;
  }

  function restore() {
    if (!saved) return;
    const view = saved;
    release();
    move(view);
  }

  // Geser pointer bawaan model-viewer bisa membawa kamera ke bawah tanah atau keluar arena.
  function limitTarget() {
    const { theta, phi, radius } = viewer.getCameraOrbit();
    const { x, y, z } = viewer.getCameraTarget();
    if (withinLimits([x, y, z])) return;
    const inside = keepInside([x, y, z], outwardFrom(theta, phi), radius);
    viewer.cameraOrbit = `${theta}rad ${phi}rad ${inside.radius}m`;
    viewer.cameraTarget = toMeters(inside.target);
  }

  viewer.addEventListener('camera-change', ({ detail }) => {
    if (frame !== 0) return;
    if (detail.source === 'user-interaction') goal = null;
    if (goal === null) limitTarget();
  });
  new ResizeObserver(() => {
    if (focused && untouched()) move(hotspotView(focused));
  }).observe(viewer);

  return { move, focus, release, restore, focusing: () => focused !== null };
}
