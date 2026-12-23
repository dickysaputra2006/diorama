import { createGallery } from './galeri.js?v=20261223.1';
import { createHotspotLayer } from './hotspots.js?v=20261223.1';
import { createCamera } from './kamera.js?v=20261223.1';
import { createControls } from './kontrol.js?v=20261223.1';
import { createPanel } from './panel.js?v=20261223.1';
import { createStageNav } from './stages.js?v=20261223.1';
import { createTutorial } from './tutorial.js?v=20261223.1';

const mobile = matchMedia('(width <= 768px)');
const assetVersion = new URL(import.meta.url).search;
const viewer = document.querySelector('#viewer');
const loading = document.querySelector('#loading');
const progress = document.querySelector('#model-progress');
const status = document.querySelector('#status');
const help = document.querySelector('#help');
const lightbox = document.querySelector('#galeri-lightbox');
const creditsButton = document.querySelector('#credits');
const onboardingKey = 'tiwah-onboarding-seen';
let loadFailed = false;
let photos = {};
let stageBeforeTutorial = null;

function showError(message) {
  loadFailed = true;
  loading.hidden = false;
  progress.hidden = true;
  status.textContent = message;
}

async function loadData(name, directory = 'content') {
  const response = await fetch(`./${directory}/${name}.json${assetVersion}`);
  if (!response.ok) throw new Error(`${name}.json (HTTP ${response.status})`);
  return response.json();
}

const controls = createControls(viewer, document.querySelector('.viewer-tools'));
const gallery = createGallery(document.querySelector('#galeri'), lightbox, controls.setPaused);
const hotspotLayer = createHotspotLayer(viewer, document.querySelector('#panel'), (content, trigger) => {
  panel.show({ ...content, photos: photos[content.hotspotId] }, trigger);
  camera.focus(content.hotspotId, trigger.dataset.position);
});
const camera = createCamera(viewer, document.querySelector('#panel'), mobile);
const panel = createPanel({
  gallery,
  modalOpen: () => lightbox.open || tutorial.isOpen(),
  mobile,
  onClose: () => {
    hotspotLayer.clearSelection();
    camera.restore();
  },
});
const nav = createStageNav({
  container: document.querySelector('#stage-nav'),
  camera,
  mobile,
  filterHotspots: hotspotLayer.filterByHotspotIds,
  showPanel: panel.show,
  hidePanel: panel.hide,
});

// Tutorial memperagakan keadaan aplikasi yang asli, lalu kembali ke tahap semula.
function setTutorialScene(scene) {
  if (scene === 'awal') {
    if (stageBeforeTutorial !== null) nav.select(stageBeforeTutorial);
    stageBeforeTutorial = null;
    return;
  }
  stageBeforeTutorial ??= nav.activeIndex();
  nav.select(nav.firstWithHotspots());
  if (scene === 'titik' && mobile.matches) panel.minimize();
  if (scene === 'hotspot') viewer.querySelector('.hotspot:not([hidden])').click();
}

const tutorial = createTutorial({
  viewer,
  mobile,
  setScene: setTutorialScene,
  onClose: () => {
    controls.setPaused(false);
    help.focus({ preventScroll: true });
    try {
      localStorage.setItem(onboardingKey, '1');
    } catch {
      // Bantuan tetap bisa dipakai pada sesi ini jika penyimpanan diblokir.
    }
  },
});

function openTutorial() {
  controls.setPaused(true);
  tutorial.open();
}

help.addEventListener('click', openTutorial);

function firstVisit() {
  try {
    return localStorage.getItem(onboardingKey) !== '1';
  } catch {
    return true;
  }
}

viewer.addEventListener('progress', (event) => {
  progress.value = event.detail.totalProgress;
});
viewer.addEventListener('load', () => {
  if (!loadFailed) loading.hidden = true;
});
viewer.addEventListener('error', () => {
  showError('Model 3D gagal dimuat. Pastikan models/diorama_tiwah.glb ada dan halaman dibuka lewat server lokal.');
});
if (viewer.loaded) loading.hidden = true;

async function init() {
  try {
    const [hotspots, stages, credits, photoData, references, tutorialData] = await Promise.all([
      ...['hotspots', 'stages', 'credits', 'foto'].map((name) => loadData(name)),
      loadData('referensi', 'data').catch(() => null),
      loadData('tutorial').catch(() => null),
    ]);
    if (![hotspots, stages, credits].every(Array.isArray)) throw new Error('format data bukan daftar');
    if (!photoData || typeof photoData !== 'object' || Array.isArray(photoData) ||
        !Object.values(photoData).every(Array.isArray)) {
      throw new Error('format data galeri tidak valid');
    }
    photos = photoData;
    hotspotLayer.render(hotspots);
    nav.render(stages);
    creditsButton.disabled = false;
    creditsButton.addEventListener('click', () => {
      panel.hide();
      panel.show({ title: 'Sumber & Kredit', groups: credits, references }, creditsButton);
    });
    if (tutorialData) {
      tutorial.render(tutorialData);
      help.disabled = false;
      if (firstVisit()) {
        if (viewer.loaded) openTutorial();
        else viewer.addEventListener('load', openTutorial, { once: true });
      }
    }
  } catch (error) {
    showError(`Data gagal dimuat: ${error.message}.`);
  }
}

init();
