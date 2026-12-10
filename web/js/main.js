import { createGallery } from './galeri.js';
import { createHotspotLayer } from './hotspots.js';
import { createControls } from './kontrol.js';
import { createStageNav } from './stages.js';

const DATA_URLS = {
  hotspots: './content/hotspots.json',
  stages: './content/stages.json',
  credits: './content/credits.json',
  photos: './content/foto.json',
};
const NARROW_QUERY = '(max-width: 599px)';
const NARROW_RADIUS_SCALE = 1.7;
const CREDITS_LABEL = 'Sumber & Kredit';

const viewer = document.querySelector('#viewer');
const status = document.querySelector('#status');
const stageNav = document.querySelector('#stage-nav');
const stage = document.querySelector('.stage');
const panel = document.querySelector('#panel');
const panelTitle = document.querySelector('#panel-title');
const panelBody = document.querySelector('#panel-body');
const lightbox = document.querySelector('#galeri-lightbox');

function showStatus(message) {
  status.textContent = message;
  status.hidden = false;
}

function isNarrow() {
  return window.matchMedia(NARROW_QUERY).matches;
}

function toOrbit(orbit) {
  if (!isNarrow()) {
    return orbit;
  }
  return orbit.replace(/(\d+(?:\.\d+)?)m$/, (match, radius) => `${Math.round(Number(radius) * NARROW_RADIUS_SCALE)}m`);
}

function buildParagraph(className, text) {
  const paragraph = document.createElement('p');
  paragraph.className = className;
  paragraph.textContent = text;
  return paragraph;
}

function hasText(value) {
  return typeof value === 'string' && value.trim() !== '';
}

function buildList(items) {
  const list = document.createElement('ul');
  list.className = 'panel__list';
  items.forEach((entry) => {
    const item = document.createElement('li');
    item.textContent = entry;
    list.append(item);
  });
  return list;
}

function buildPanelBody(content) {
  const nodes = [];
  if (hasText(content.summary)) {
    nodes.push(buildParagraph('panel__text', content.summary));
  }
  if (hasText(content.filosofi)) {
    nodes.push(buildParagraph('panel__label', 'Filosofi'));
    nodes.push(buildParagraph('panel__text', content.filosofi));
  }
  if (Array.isArray(content.points) && content.points.length > 0) {
    nodes.push(buildList(content.points));
  }
  if (Array.isArray(content.jenis) && content.jenis.length > 0) {
    nodes.push(buildParagraph('panel__label', 'Jenis'));
    nodes.push(buildList(content.jenis));
  }
  if (hasText(content.catatan)) {
    nodes.push(buildParagraph('panel__note', content.catatan));
  }
  if (Array.isArray(content.groups)) {
    content.groups.forEach((group) => {
      const items = Array.isArray(group.items) ? group.items.filter(hasText) : [];
      if (!hasText(group.title) || items.length === 0) {
        return;
      }
      nodes.push(buildParagraph('panel__label', group.title));
      nodes.push(buildList(items));
    });
  }
  if (hasText(content.source)) {
    nodes.push(buildParagraph('panel__source', `Sumber: ${content.source}`));
  }
  return nodes;
}

let panelTrigger = null;
let panelRestoresFocus = false;
let photos = {};

function showPanel(content) {
  if (!panel.open) {
    panelTrigger = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    panel.show();
  }
  panelTitle.textContent = content.title;
  panelBody.replaceChildren(...buildPanelBody(content));
  gallery.render(photos[content.hotspotId]);
  panel.scrollTop = 0;
}

function hidePanel() {
  if (!panel.open) {
    return;
  }
  panelRestoresFocus = panel.contains(document.activeElement);
  panel.close();
}

panel.addEventListener('close', () => {
  if (panelRestoresFocus && panelTrigger !== null) {
    panelTrigger.focus();
  }
  panelRestoresFocus = false;
  panelTrigger = null;
});

function loadJson(url) {
  return fetch(url).then((response) => {
    if (!response.ok) {
      throw new Error(`${url} (HTTP ${response.status})`);
    }
    return response.json();
  });
}

const hotspotLayer = createHotspotLayer(viewer, showPanel);
const controls = createControls(viewer, stage);
const gallery = createGallery(document.querySelector('#galeri'), lightbox, controls.setPaused);
const nav = createStageNav({
  container: stageNav,
  viewer,
  filterHotspots: hotspotLayer.filterByHotspotIds,
  showPanel,
  hidePanel,
  toOrbit,
});

function addCreditsButton(credits) {
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'stage-nav__button';
  button.textContent = CREDITS_LABEL;
  button.addEventListener('click', () => {
    showPanel({ title: CREDITS_LABEL, groups: credits });
  });
  stageNav.append(button);
}

async function init() {
  try {
    const [hotspots, stages, credits, photoData] = await Promise.all([
      loadJson(DATA_URLS.hotspots),
      loadJson(DATA_URLS.stages),
      loadJson(DATA_URLS.credits),
      loadJson(DATA_URLS.photos),
    ]);
    if (!Array.isArray(hotspots) || !Array.isArray(stages) || !Array.isArray(credits)) {
      throw new Error('format data bukan daftar');
    }
    if (photoData === null || typeof photoData !== 'object' || Array.isArray(photoData) ||
        !Object.values(photoData).every(Array.isArray)) {
      throw new Error('format data galeri tidak valid');
    }
    photos = photoData;
    hotspotLayer.render(hotspots);
    nav.render(stages);
    addCreditsButton(credits);
    if (isNarrow()) {
      nav.selectAll();
    }
  } catch (error) {
    showStatus(`Data gagal dimuat: ${error.message}.`);
  }
}

document.addEventListener('keydown', (event) => {
  if (event.key === 'Escape' && !lightbox.open) {
    hidePanel();
  }
});

document.addEventListener('pointerdown', (event) => {
  if (panel.open && !lightbox.open && !panel.contains(event.target)) {
    hidePanel();
  }
});

viewer.addEventListener('load', () => {
  status.hidden = true;
});

viewer.addEventListener('error', () => {
  showStatus('Model 3D gagal dimuat. Pastikan models/diorama_tiwah.glb ada dan halaman dibuka lewat server lokal.');
});

init();
