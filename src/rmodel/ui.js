// Small helpers for the page. Every text goes in as text (textContent and text nodes), never as HTML.

export const byId = (id) => document.getElementById(id);

/** el('button', { class: 'row', onclick }, 'Label', child, …). Empty children are left out. */
export function el(tag, settings = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(settings)) {
    if (value === undefined || value === null || value === false) continue;
    if (key === 'class') node.className = value;
    else if (key.startsWith('on')) node.addEventListener(key.slice(2), value);
    else if (key === 'style' || key.includes('-') || key === 'role') node.setAttribute(key, value);
    else node[key] = value;
  }
  node.append(...children.flat().filter((child) => child !== null && child !== undefined && child !== false && child !== ''));
  return node;
}

export const slug = (text) => text.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || 'view';

/** A small picture for a row of the list: the picture itself, the colours of a drawn one, or a brass sign of its shelf (rmodel.html). */
export function thumbOf(entry) {
  if (entry.thumb) return el('img', { class: 'thumb', src: entry.thumb, alt: '', loading: 'lazy', decoding: 'async' });
  if (entry.swatch) {
    const step = 100 / entry.swatch.length;
    const stops = entry.swatch.map((colour, i) => `${colour} ${i * step}% ${(i + 1) * step}%`).join(', ');
    return el('span', { class: 'thumb', style: `background: linear-gradient(135deg, ${stops})`, 'aria-hidden': 'true' });
  }
  return el('span', { class: `thumb sign of-${entry.cat}`, 'aria-hidden': 'true' });
}
