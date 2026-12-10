const KEY_ACTIONS = {
  KeyW: 'maju', KeyS: 'mundur', KeyA: 'kiri', KeyD: 'kanan', KeyQ: 'putar-kiri', KeyE: 'putar-kanan',
};

const PAD_ACTIONS = [
  { action: 'maju', glyph: '▲', label: 'Gerak maju' },
  { action: 'kiri', glyph: '◀', label: 'Geser ke kiri' },
  { action: 'kanan', glyph: '▶', label: 'Geser ke kanan' },
  { action: 'mundur', glyph: '▼', label: 'Gerak mundur' },
];

const TURN_ACTIONS = [
  { action: 'putar-kiri', glyph: '⟲', label: 'Putar pandangan ke kiri' },
  { action: 'putar-kanan', glyph: '⟳', label: 'Putar pandangan ke kanan' },
];

const SPEED = 3.2;
const TURN_RATE = 60;
const TARGET_LIMIT = 16;
const TARGET_MIN_Y = 0.3;
const RAD_TO_DEG = 180 / Math.PI;
const TEXT_TAGS = ['INPUT', 'TEXTAREA', 'SELECT'];

function onTextField(element) {
  return element !== null && (element.isContentEditable || TEXT_TAGS.includes(element.tagName));
}

export function createControls(viewer, container) {
  const held = new Set();
  let frame = 0;
  let previous = 0;
  let goal = null;
  let paused = false;

  function mulai() {
    if (goal !== null) {
      return;
    }
    const target = viewer.getCameraTarget();
    const orbit = viewer.getCameraOrbit();
    goal = { x: target.x, y: Math.max(target.y, TARGET_MIN_Y), z: target.z, theta: orbit.theta, phi: orbit.phi, radius: orbit.radius };
  }

  function apply(delta) {
    if (!viewer.loaded) {
      return;
    }
    mulai();
    if (held.has('putar-kiri')) {
      goal.theta -= (TURN_RATE / RAD_TO_DEG) * delta;
    }
    if (held.has('putar-kanan')) {
      goal.theta += (TURN_RATE / RAD_TO_DEG) * delta;
    }
    const sin = Math.sin(goal.theta);
    const cos = Math.cos(goal.theta);
    const maju = (held.has('maju') ? 1 : 0) - (held.has('mundur') ? 1 : 0);
    const geser = (held.has('kanan') ? 1 : 0) - (held.has('kiri') ? 1 : 0);
    const panjang = Math.hypot(maju, geser);
    const step = panjang > 0 ? (SPEED * delta) / panjang : 0;
    goal.x += (-sin * maju + cos * geser) * step;
    goal.z += (-cos * maju - sin * geser) * step;
    const radius = Math.hypot(goal.x, goal.z);
    if (radius > TARGET_LIMIT) {
      goal.x *= TARGET_LIMIT / radius;
      goal.z *= TARGET_LIMIT / radius;
    }
    viewer.cameraOrbit = `${goal.theta * RAD_TO_DEG}deg ${goal.phi * RAD_TO_DEG}deg ${goal.radius}m`;
    viewer.cameraTarget = `${goal.x}m ${goal.y}m ${goal.z}m`;
  }

  function step(now) {
    const delta = Math.min((now - previous) / 1000, 0.1);
    previous = now;
    apply(delta);
    if (held.size === 0) {
      frame = 0;
      goal = null;
      return;
    }
    frame = requestAnimationFrame(step);
  }

  function press(action) {
    if (held.has(action)) {
      return;
    }
    held.add(action);
    if (frame === 0) {
      previous = performance.now();
      frame = requestAnimationFrame(step);
    }
  }

  function release(action) {
    held.delete(action);
  }

  function createButton(action, glyph, label) {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = `pad__tombol pad__tombol--${action}`;
    button.textContent = glyph;
    button.setAttribute('aria-label', label);
    button.addEventListener('pointerdown', (event) => {
      if (paused) {
        return;
      }
      event.preventDefault();
      button.setPointerCapture(event.pointerId);
      press(action);
    });
    button.addEventListener('pointerup', () => release(action));
    button.addEventListener('pointercancel', () => release(action));
    button.addEventListener('lostpointercapture', () => release(action));
    button.addEventListener('click', (event) => {
      if (event.detail !== 0 || paused || held.size > 0) return;
      held.add(action);
      apply(0.15);
      held.delete(action);
      goal = null;
    });
    button.addEventListener('contextmenu', (event) => event.preventDefault());
    return button;
  }

  const pad = document.createElement('div');
  const toggle = document.querySelector('#control-toggle');
  pad.id = 'camera-pad';
  pad.className = 'pad';
  pad.hidden = true;
  pad.setAttribute('role', 'group');
  pad.setAttribute('aria-label', 'Kontrol kamera');
  [...PAD_ACTIONS, ...TURN_ACTIONS].forEach((item) => {
    pad.append(createButton(item.action, item.glyph, item.label));
  });
  container.append(pad);
  toggle.addEventListener('click', () => {
    pad.hidden = !pad.hidden;
    toggle.setAttribute('aria-expanded', String(!pad.hidden));
  });

  document.addEventListener('keydown', (event) => {
    const action = KEY_ACTIONS[event.code];
    if (paused || action === undefined || event.ctrlKey || event.altKey || event.metaKey || onTextField(document.activeElement)) {
      return;
    }
    event.preventDefault();
    press(action);
  });

  document.addEventListener('keyup', (event) => {
    if (KEY_ACTIONS[event.code] !== undefined) {
      release(KEY_ACTIONS[event.code]);
    }
  });

  window.addEventListener('blur', () => held.clear());

  function setPaused(value) {
    paused = value;
    pad.inert = value;
    if (value) {
      held.clear();
      cancelAnimationFrame(frame);
      frame = 0;
      goal = null;
    }
  }

  return { setPaused };
}
