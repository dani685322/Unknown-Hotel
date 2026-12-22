// The hat stand of the Cloakroom: hats and coats, and a mirror in which your guest turns round in them.
import * as THREE from 'three';
import { COATS, HATS, loadOutfit, takeOutfit } from '../data/outfits.js';
import { loadWallet } from '../data/shop.js';
import { createCreature } from '../entities/monsterModels.js';
import { dress } from '../entities/outfit.js';
import './outfits.css';

const pictures = import.meta.glob('../assets/icons/hats/*.webp', { eager: true, query: '?url', import: 'default' });
const pictureOf = (id) => pictures[`../assets/icons/hats/${id}.webp`] ?? '';
export const OWN_COAT = 0xc79a4b;

const element = (tag, className, text = '') => {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text) node.textContent = text;
  return node;
};

/** The figure in the mirror. It has a small picture of its own, which only runs while the hat stand is open. */
class Mirror {
  constructor(canvas) {
    this.renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true });
    this.renderer.outputEncoding = THREE.sRGBEncoding;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.setPixelRatio(Math.min(1.5, window.devicePixelRatio || 1));
    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(27, 1, 0.1, 20);
    this.camera.position.set(0, 1.35, 5.4);
    this.camera.lookAt(0, 1.12, 0);
    const key = new THREE.DirectionalLight(0xffe0b0, 2.1);
    key.position.set(1.6, 3, 3);
    const rim = new THREE.DirectionalLight(0x7fa8ff, 1.1);
    rim.position.set(-2.4, 2.2, -2.6);
    this.scene.add(new THREE.HemisphereLight(0xffe6c4, 0x2a1810, 0.85), key, rim);
    this.figure = createCreature('explorer', { accent: OWN_COAT });
    this.figure.play('idle');
    this.scene.add(this.figure.mesh);
    this.turn = 0.35;
    this.last = 0;
    this.running = false;
    let held = null;
    canvas.addEventListener('pointerdown', (event) => { held = event.clientX; canvas.setPointerCapture(event.pointerId); });
    canvas.addEventListener('pointermove', (event) => { if (held === null) return; this.turn += (event.clientX - held) * 0.012; held = event.clientX; this.rested = 0; });
    canvas.addEventListener('pointerup', () => { held = null; });
  }
  start() {
    if (this.running) return;
    this.running = true;
    this.last = performance.now();
    const frame = (now) => {
      if (!this.running) return;
      requestAnimationFrame(frame);
      const dt = Math.min(0.1, (now - this.last) / 1000);
      this.last = now;
      this.draw(dt);
    };
    requestAnimationFrame(frame);
  }
  stop() { this.running = false; }
  draw(dt) {
    const canvas = this.renderer.domElement;
    const [width, height] = [canvas.clientWidth, canvas.clientHeight];
    if (!width || !height) return;
    if (this.width !== width || this.height !== height) {
      Object.assign(this, { width, height });
      this.renderer.setSize(width, height, false);
      this.camera.aspect = width / height;
      this.camera.updateProjectionMatrix();
    }
    this.rested = (this.rested ?? 9) + dt;
    if (this.rested > 1.5) this.turn += dt * 0.35;
    this.figure.mesh.rotation.y = this.turn;
    this.figure.update(dt);
    this.renderer.render(this.scene, this.camera);
  }
}

export class OutfitShop {
  /** `onChange` hears what is worn now; `say` shows a line under the board; `onBuy` plays the coins. */
  constructor(root, { onChange, onBuy, say }) {
    Object.assign(this, { root, onChange, onBuy, say });
    const canvas = element('canvas', 'outfit-mirror');
    canvas.setAttribute('aria-label', 'Your guest in the mirror. Drag to turn round.');
    canvas.setAttribute('role', 'img');
    const glass = element('div', 'outfit-glass');
    glass.append(canvas);
    this.canvas = canvas;
    this.hats = element('div', 'outfit-hats');
    this.coats = element('div', 'outfit-coats');
    this.coats.setAttribute('role', 'group');
    this.coats.setAttribute('aria-label', 'Coats');
    const side = element('div', 'outfit-side');
    side.append(this.hats, element('h3', '', 'Coats'), this.coats);
    root.append(glass, side);
  }
  open() {
    this.mirror ??= new Mirror(this.canvas);
    this.show();
    this.mirror.start();
  }
  close() { this.mirror?.stop(); }

  take(kind, thing) {
    const result = takeOutfit(kind, thing.id);
    if (!result.ok) { this.say(result.reason); this.show(); return; }
    this.say(result.bought ? `${thing.name} is yours.` : '');
    if (result.bought) this.onBuy?.();
    this.onChange?.(result.outfit);
    this.show();
    this.mirror?.figure.play(result.bought ? 'cheer' : 'wave', { next: 'idle' });
  }

  show() {
    const outfit = loadOutfit();
    const { bank } = loadWallet();
    if (this.mirror) dress(this.mirror.figure, outfit, OWN_COAT);
    const focused = document.activeElement?.dataset?.outfit;
    const state = (kind, { id, price }) => (outfit[kind] === id ? 'Worn' : outfit.owned.includes(id) ? 'Put on' : `${price} gold`);
    this.hats.replaceChildren(...HATS.map((hat) => {
      const button = element('button', 'outfit-hat');
      button.type = 'button';
      button.dataset.outfit = hat.id;
      button.title = hat.text;
      button.setAttribute('aria-pressed', String(outfit.hat === hat.id));
      const image = element('img');
      image.src = pictureOf(hat.id);
      image.alt = '';
      image.width = image.height = 96;
      const line = state('hat', hat);
      button.classList.toggle('is-dear', !outfit.owned.includes(hat.id) && bank < hat.price);
      button.append(image, element('b', '', hat.name), element('em', '', line));
      button.addEventListener('click', () => this.take('hat', hat));
      return button;
    }));
    this.coats.replaceChildren(...COATS.map((coat) => {
      const button = element('button', 'outfit-coat');
      button.type = 'button';
      button.dataset.outfit = coat.id;
      button.setAttribute('aria-pressed', String(outfit.coat === coat.id));
      button.style.setProperty('--coat', `#${(coat.color ?? OWN_COAT).toString(16).padStart(6, '0')}`);
      button.classList.toggle('is-dear', !outfit.owned.includes(coat.id) && bank < coat.price);
      button.append(element('i'), element('b', '', coat.name), element('em', '', state('coat', coat)));
      button.addEventListener('click', () => this.take('coat', coat));
      return button;
    }));
    if (focused) this.root.querySelector(`[data-outfit="${focused}"]`)?.focus();
  }
}
