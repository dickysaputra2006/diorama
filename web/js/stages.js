const LABELS = ['Pendahuluan', 'Persiapan', 'Pembukaan', 'Sarana Sakral', 'Tulang', 'Manganjan', 'Sandung', 'Penutupan'];
const DEFAULT_FOV = '30deg';

export function createStageNav({ container, camera, mobile, filterHotspots, showPanel, hidePanel }) {
  const previous = document.querySelector('#previous-stage');
  const next = document.querySelector('#next-stage');
  const count = document.querySelector('#stage-count');
  const reset = document.querySelector('#reset');
  const timeline = container.parentElement;
  let stages = [];
  let all;
  let buttons = [];
  let active = -1;

  function updateFades() {
    const left = container.scrollLeft;
    timeline.toggleAttribute('data-fade-left', left > 1);
    timeline.toggleAttribute('data-fade-right', container.scrollWidth - container.clientWidth - left > 1);
  }

  function moveCamera(immediate = false) {
    const stage = stages[active] ?? all;
    if (!stage) return;
    const orbit = mobile.matches
      ? stage.mobileCameraOrbit ?? stage.cameraOrbit.replace(/([\d.]+)m$/, (_, radius) => `${Math.round(Number(radius) * 1.7)}m`)
      : stage.cameraOrbit;
    const target = mobile.matches ? stage.mobileCameraTarget ?? stage.cameraTarget : stage.cameraTarget;
    camera.move({ orbit, target, fov: DEFAULT_FOV }, immediate);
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
    camera.release();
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
  reset.addEventListener('click', () => moveCamera(true));
  container.addEventListener('scroll', updateFades, { passive: true });
  new ResizeObserver(() => {
    if (buttons[active]) centerChip(buttons[active]);
    updateFades();
  }).observe(container);

  mobile.addEventListener('change', () => {
    if (!camera.focusing()) moveCamera(true);
    if (buttons[active]) centerChip(buttons[active]);
  });

  return {
    render,
    select,
    activeIndex: () => active,
    firstWithHotspots: () => stages.findIndex(({ hotspots }) => hotspots.length > 0),
  };
}
