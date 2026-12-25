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
  // Hanya tiang Hatue, tempat titiknya berada. Pusat ketiga Sapundu jatuh di dekat Sandung.
  sapundu: { min: [-2.88, 0, -9.83], max: [-2.32, 2.7, -9.37], theta: 0, phi: 74 },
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

function withinLimits([x, y, z]) {
  return y >= TARGET_MIN_Y - LIMIT_TOLERANCE && Math.hypot(x, z) <= TARGET_LIMIT + LIMIT_TOLERANCE;
}

// Menggeser target ke arah kamera di garis pandang tidak mengubah gambar, jadi itu dicoba dulu.
function keepInside(target, outward, radius) {
  const slideBy = (slide) => target.map((value, i) => value + outward[i] * slide);
  let slide = 0;
  while (!withinLimits(slideBy(slide)) && radius - slide > MIN_RADIUS) {
    slide = Math.min(slide + SLIDE_STEP, radius - MIN_RADIUS);
  }
  const [x, y, z] = slideBy(slide);
  const scale = Math.min(1, TARGET_LIMIT / Math.hypot(x, z));
  return { target: [x * scale, Math.max(y, TARGET_MIN_Y), z * scale], radius: radius - slide };
}

// FOV terkecil yang memuat seluruh objek dan titiknya saat kamera menghadap pusat objek.
function fitObject({ min, max }, center, marker, theta, phi, radius, aspect, reach) {
  const right = [Math.cos(theta), 0, -Math.sin(theta)];
  const up = [-Math.sin(theta) * Math.cos(phi), Math.sin(phi), -Math.cos(theta) * Math.cos(phi)];
  const outward = outwardFrom(theta, phi);
  const points = [marker];
  for (const x of [min[0], max[0]]) {
    for (const y of [min[1], max[1]]) {
      for (const z of [min[2], max[2]]) points.push([x, y, z]);
    }
  }
  return Math.max(...points.map((point) => {
    const offset = point.map((value, i) => value - center[i]);
    const distance = radius - dot(offset, outward);
    return Math.max(
      Math.abs(dot(offset, right)) / (distance * aspect * 0.88),
      Math.abs(dot(offset, up)) / (distance * reach),
    );
  }));
}

export function createCamera(viewer, panel, mobile) {
  const stage = viewer.parentElement;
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

  // Diukur dari stage karena kotak viewer sendiri ikut bergeser.
  function coveredHeight() {
    if (!mobile.matches || !panel.open) return 0;
    const bottom = stage.getBoundingClientRect().top + stage.clientTop + viewer.offsetTop + viewer.offsetHeight;
    return Math.max(0, bottom - panel.getBoundingClientRect().top);
  }

  // Kanvas yang digeser ke atas sheet, bukan target kamera, supaya poros putar tetap di pusat objek.
  function centerCanvas() {
    const shift = focused ? Math.round(coveredHeight() / 2) : 0;
    viewer.style.transform = shift ? `translateY(${-shift}px)` : '';
  }

  function hotspotView({ id, position }) {
    const view = VIEWS[id];
    const theta = view.theta / RAD_TO_DEG;
    const phi = view.phi / RAD_TO_DEG;
    const height = viewer.offsetHeight;
    const aspect = viewer.offsetWidth / height;
    const aspectScale = Math.max(1, viewer.getIdealAspect() / aspect);
    const visible = height - coveredHeight();
    const reach = (visible - 2 * Math.min(24, visible * 0.2)) / height;
    const center = view.min.map((value, i) => (value + view.max[i]) / 2);
    const marker = position.trim().split(/\s+/).map(Number.parseFloat);
    const widest = halfTangent(DEFAULT_FOV) * aspectScale;

    let radius = MIN_RADIUS;
    let halfFov = fitObject(view, center, marker, theta, phi, radius, aspect, reach);
    while (halfFov > widest && radius < MAX_RADIUS) {
      radius += 1;
      halfFov = fitObject(view, center, marker, theta, phi, radius, aspect, reach);
    }
    const fov = Math.min(DEFAULT_FOV, Math.max(CLOSEUP_FOV, toFov(halfFov / aspectScale)));
    return { orbit: `${view.theta}deg ${view.phi}deg ${radius}m`, target: toMeters(center), fov: `${fov}deg` };
  }

  function focus(id, position) {
    if (!viewer.loaded || !VIEWS[id]) return;
    saved ??= currentView();
    focused = { id, position };
    centerCanvas();
    move(hotspotView(focused));
  }

  function release() {
    saved = null;
    focused = null;
    centerCanvas();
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
    centerCanvas();
    if (focused && untouched()) move(hotspotView(focused));
  }).observe(viewer);
  new ResizeObserver(centerCanvas).observe(panel);

  return { move, focus, release, restore, focusing: () => focused !== null };
}
