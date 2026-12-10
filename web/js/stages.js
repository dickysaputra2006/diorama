const LABELS = ['Pendahuluan', 'Persiapan', 'Pembukaan', 'Sarana Sakral', 'Tulang', 'Manganjan', 'Sandung', 'Penutupan'];
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
const narrow = matchMedia('(max-width: 767px)');

export function createStageNav({ container, viewer, filterHotspots, showPanel, hidePanel }) {
  const all = {
    id: 'semua',
    title: 'Tampilkan semua hotspot',
    cameraOrbit: viewer.getAttribute('camera-orbit'),
    cameraTarget: viewer.getAttribute('camera-target'),
  };
  const previous = document.querySelector('#previous-stage');
  const next = document.querySelector('#next-stage');
  const count = document.querySelector('#stage-count');
  const reset = document.querySelector('#reset');
  const timeline = container.parentElement;
  let stages = [];
  let buttons = [];
  let active = -1;
  let cameraRevision = false;

  function updateFades() {
    const left = container.scrollLeft;
    timeline.toggleAttribute('data-fade-left', left > 1);
    timeline.toggleAttribute('data-fade-right', container.scrollWidth - container.clientWidth - left > 1);
  }

  function moveCamera(immediate = false) {
    const stage = stages[active] ?? all;
    const orbit = narrow.matches
      ? stage.cameraOrbit.replace(/([\d.]+)m$/, (_, radius) => `${Math.round(Number(radius) * 1.7)}m`)
      : stage.cameraOrbit;
    // Reapply the preset even if user gestures changed only the live camera.
    cameraRevision = !cameraRevision;
    const space = cameraRevision ? ' ' : '';
    viewer.cameraOrbit = orbit + space;
    const target = stage === all && narrow.matches ? '-4.5m 1.5m -2.5m' : stage.cameraTarget;
    viewer.cameraTarget = target + space;
    viewer.fieldOfView = '30deg' + space;
    if (immediate || reducedMotion.matches) viewer.jumpCameraToGoal?.();
  }

  function centerChip(button, smooth) {
    const area = container.getBoundingClientRect();
    const chip = button.getBoundingClientRect();
    container.scrollBy({
      left: (chip.left + chip.right - area.left - area.right) / 2,
      behavior: smooth && !reducedMotion.matches ? 'smooth' : 'instant',
    });
  }

  function select(index, trigger, initial = false) {
    active = index;
    const stage = stages[index];
    const stageCount = stages.length - 2;
    buttons.forEach((button, position) => button.setAttribute('aria-pressed', String(position === index)));
    previous.disabled = index <= 0 || index > stageCount;
    next.disabled = index === stageCount;
    count.value = index > stageCount ? 'Semua tahapan' : index === 0 ? 'Pendahuluan' : `Tahap ${index} dari ${stageCount}`;
    filterHotspots(stage.hotspots ?? null);
    if (stage === all) hidePanel();
    else showPanel(stage, trigger);
    moveCamera(initial);
    centerChip(buttons[index], !initial);
    updateFades();
  }

  function render(list) {
    stages = [...list].sort((first, second) => first.order - second.order).concat(all);
    buttons = stages.map((stage, index) => {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'stage-nav__button';
      button.textContent = stage === all ? 'Semua' : LABELS[stage.order];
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
  new ResizeObserver(updateFades).observe(container);
  narrow.addEventListener('change', () => {
    moveCamera(true);
    if (buttons[active]) centerChip(buttons[active], false);
  });

  return { render };
}
