const EDGE = 12;
const FINGER_GAP = 56;
const FINGER_OVERLAP = 10;
const SPOT_PADDING = 6;

// Elemen yang disorot dan keadaan aplikasi untuk tiap id langkah di tutorial.json.
const STEPS = {
  kamera: { target: () => '#viewer', scene: 'awal', gesture: 'geser' },
  kontrol: { target: () => '#control-toggle', scene: 'awal' },
  tahapan: { target: () => '.tour', scene: 'awal' },
  'panel-tahap': { target: (mobile) => (mobile ? '#sheet-handle' : '#panel'), scene: 'tahap' },
  titik: { target: () => '.hotspot:not([hidden])', scene: 'titik' },
  'panel-titik': { target: () => '#panel-back', scene: 'hotspot' },
  bantuan: { target: () => '#help', scene: 'awal' },
};

function clamp(value, min, max) {
  return Math.max(min, Math.min(value, max));
}

export function createTutorial({ viewer, mobile, setScene, onClose }) {
  const dialog = document.querySelector('#tutorial');
  const spot = dialog.querySelector('.tutorial__spot');
  const finger = dialog.querySelector('.tutorial__finger');
  const card = dialog.querySelector('.tutorial__card');
  const title = dialog.querySelector('#tutorial-title');
  const text = dialog.querySelector('#tutorial-text');
  const count = dialog.querySelector('.tutorial__count');
  const skip = dialog.querySelector('.tutorial__skip');
  const back = dialog.querySelector('.tutorial__back');
  const next = dialog.querySelector('.tutorial__next');
  let content = null;
  let steps = [];
  let index = 0;
  let frame = 0;

  function place() {
    frame = 0;
    if (!dialog.open) return;
    const { target, gesture } = STEPS[steps[index].id];
    const element = document.querySelector(target(mobile.matches));
    if (!element) return;
    const box = element.getBoundingClientRect();
    const left = Math.max(4, box.left - SPOT_PADDING);
    const top = Math.max(4, box.top - SPOT_PADDING);
    const right = Math.min(innerWidth - 4, box.right + SPOT_PADDING);
    const bottom = Math.min(innerHeight - 4, box.bottom + SPOT_PADDING);
    Object.assign(spot.style, {
      left: `${left}px`, top: `${top}px`, width: `${right - left}px`, height: `${bottom - top}px`,
    });

    const { offsetWidth: width, offsetHeight: height } = card;
    const centerX = (left + right) / 2;
    let x = centerX - width / 2;
    let y;
    let tip = null;
    let direction = 'atas';
    if (bottom - top > innerHeight * 0.45) {
      if (left > width + FINGER_GAP + EDGE) {
        x = left - width - FINGER_GAP;
        y = (top + bottom - height) / 2;
        direction = 'kanan';
        tip = [left + FINGER_OVERLAP, (top + bottom) / 2];
      } else {
        y = bottom - height - EDGE;
        tip = [centerX, (top + y) / 2];
      }
    } else {
      const under = innerHeight - bottom >= top;
      const room = (under ? innerHeight - bottom : top) - height - EDGE;
      const gap = room >= FINGER_GAP ? FINGER_GAP : EDGE;
      y = under ? bottom + gap : top - gap - height;
      direction = under ? 'atas' : 'bawah';
      if (gap === FINGER_GAP) tip = [centerX, under ? bottom - FINGER_OVERLAP : top + FINGER_OVERLAP];
      // Layar pendek: popup pindah ke samping supaya tidak menutupi elemen yang disorot.
      if (room < EDGE && right - left < innerWidth / 2) {
        x = right + EDGE + width <= innerWidth ? right + EDGE : left - EDGE - width;
        y = (top + bottom - height) / 2;
      }
    }
    card.style.left = `${clamp(x, EDGE, innerWidth - width - EDGE)}px`;
    card.style.top = `${clamp(y, EDGE, innerHeight - height - EDGE)}px`;
    finger.hidden = tip === null;
    if (tip) {
      finger.style.left = `${tip[0]}px`;
      finger.style.top = `${tip[1]}px`;
      finger.dataset.arah = direction;
      finger.dataset.gerak = gesture ?? 'ketuk';
    }
  }

  function queuePlace() {
    if (dialog.open && !frame) frame = requestAnimationFrame(place);
  }

  function showStep(value) {
    index = value;
    const step = steps[index];
    const last = index === steps.length - 1;
    setScene(STEPS[step.id].scene);
    title.textContent = step.judul;
    text.textContent = mobile.matches ? step.hp : step.pc;
    count.textContent = `${index + 1}/${steps.length}`;
    back.hidden = index === 0;
    skip.hidden = last;
    next.textContent = last ? content.tombol.selesai : content.tombol.lanjut;
    place();
    next.focus({ preventScroll: true });
  }

  function selectSteps() {
    const layout = mobile.matches ? 'hp' : 'pc';
    steps = content.langkah.filter((step) => STEPS[step.id] && step[layout]);
  }

  function render(data) {
    content = data;
    skip.textContent = data.tombol.lewati;
    back.textContent = data.tombol.kembali;
  }

  function open() {
    if (!content || dialog.open) return;
    selectSteps();
    dialog.showModal();
    showStep(0);
  }

  next.addEventListener('click', () => {
    if (index === steps.length - 1) dialog.close();
    else showStep(index + 1);
  });
  back.addEventListener('click', () => showStep(index - 1));
  skip.addEventListener('click', () => dialog.close());
  dialog.addEventListener('close', () => {
    setScene('awal');
    onClose();
  });
  viewer.addEventListener('camera-change', queuePlace);
  window.addEventListener('resize', queuePlace);
  mobile.addEventListener('change', () => {
    if (!dialog.open) return;
    const { id } = steps[index];
    selectSteps();
    showStep(Math.max(0, steps.findIndex((step) => step.id === id)));
  });

  return { open, render, isOpen: () => dialog.open };
}
