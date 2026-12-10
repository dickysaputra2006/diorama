import { createGallery } from './galeri.js?v=20261210.4';
import { createHotspotLayer } from './hotspots.js?v=20261210.4';
import { createControls } from './kontrol.js?v=20261210.4';
import { createPanel } from './panel.js?v=20261210.4';
import { createStageNav } from './stages.js?v=20261210.4';

const mobile = matchMedia('(width <= 768px)');
const assetVersion = new URL(import.meta.url).search;
const viewer = document.querySelector('#viewer');
const loading = document.querySelector('#loading');
const progress = document.querySelector('#model-progress');
const status = document.querySelector('#status');
const help = document.querySelector('#help');
const onboarding = document.querySelector('#onboarding');
const lightbox = document.querySelector('#galeri-lightbox');
const creditsButton = document.querySelector('#credits');
const onboardingKey = 'tiwah-onboarding-seen';
let loadFailed = false;
let photos = {};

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
  const position = trigger.dataset.position;
  const startOrbit = viewer.getCameraOrbit();
  panel.show({ ...content, photos: photos[content.hotspotId] }, trigger);
  nav.focusHotspot(content.hotspotId, position, startOrbit);
});
const panel = createPanel({
  gallery,
  modalOpen: () => lightbox.open || onboarding.open,
  mobile,
  onClose: () => {
    hotspotLayer.clearSelection();
    nav.restoreHotspot();
  },
});
const nav = createStageNav({
  container: document.querySelector('#stage-nav'),
  viewer,
  mobile,
  filterHotspots: hotspotLayer.filterByHotspotIds,
  showPanel: panel.show,
  hidePanel: panel.hide,
});

function openHelp() {
  onboarding.showModal();
  controls.setPaused(true);
}

help.addEventListener('click', openHelp);
onboarding.addEventListener('close', () => {
  controls.setPaused(false);
  help.focus({ preventScroll: true });
  try {
    localStorage.setItem(onboardingKey, '1');
  } catch {
    // Bantuan tetap bisa dipakai pada sesi ini jika penyimpanan diblokir.
  }
});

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
    const [hotspots, stages, credits, photoData, references] = await Promise.all([
      ...['hotspots', 'stages', 'credits', 'foto'].map((name) => loadData(name)),
      loadData('referensi', 'data').catch(() => null),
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
    if (firstVisit() && !onboarding.open) openHelp();
  } catch (error) {
    showError(`Data gagal dimuat: ${error.message}.`);
  }
}

init();
