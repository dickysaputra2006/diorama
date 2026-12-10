export function createGallery(section, lightbox, setControlsPaused) {
  const strip = section.querySelector('.galeri__strip');
  const arrows = section.querySelector('.galeri__arrows');
  const [previous, next] = arrows.querySelectorAll('button');
  const image = lightbox.querySelector('.lightbox__image');
  const title = lightbox.querySelector('#lightbox-title');
  const author = lightbox.querySelector('.lightbox__author');
  const credit = lightbox.querySelector('.lightbox__credit');
  const source = lightbox.querySelector('.lightbox__source');
  let trigger = null;

  function updateArrows() {
    const remaining = strip.scrollWidth - strip.clientWidth;
    arrows.hidden = remaining <= 1;
    previous.disabled = strip.scrollLeft <= 1;
    next.disabled = strip.scrollLeft >= remaining - 1;
  }

  function scroll(direction) {
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    strip.scrollBy({ left: direction * strip.clientWidth, behavior: reducedMotion ? 'instant' : 'smooth' });
  }

  previous.addEventListener('click', () => scroll(-1));
  next.addEventListener('click', () => scroll(1));
  strip.addEventListener('scroll', updateArrows, { passive: true });
  new ResizeObserver(updateArrows).observe(strip);

  function openPhoto(photo, button) {
    trigger = button;
    image.alt = photo.judul;
    image.src = photo.file;
    title.textContent = photo.judul;
    author.textContent = `Foto: ${photo.pembuat}`;
    credit.textContent = `${photo.lisensi} · ${photo.platform}`;
    source.href = photo.sumber;
    lightbox.showModal();
    setControlsPaused(true);
  }

  lightbox.addEventListener('close', () => {
    setControlsPaused(false);
    trigger?.focus({ preventScroll: true });
    trigger = null;
  });

  function createThumbnail(photo) {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'galeri__thumbnail';

    const thumbnail = document.createElement('img');
    thumbnail.alt = photo.judul;
    thumbnail.loading = 'lazy';
    thumbnail.width = 96;
    thumbnail.height = 72;
    thumbnail.src = photo.thumb;
    button.append(thumbnail);
    button.addEventListener('click', () => openPhoto(photo, button));
    return button;
  }

  function render(photos = []) {
    section.hidden = photos.length === 0;
    strip.replaceChildren(...photos.map(createThumbnail));
    strip.scrollLeft = 0;
    updateArrows();
  }

  return { render };
}
