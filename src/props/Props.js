// Original Victorian-hotel props for the first-person hallway game.
// Geometry and materials are cached and flagged `userData.shared` so rooms can be
// disposed without destroying the pieces every other room is still using.
import * as THREE from 'three';
import { createHalo } from '../graphics/Glow.js';
import { RoomLight } from '../graphics/LightPool.js';
import { copyPiece } from './hotelModels.js';

const geoCache = new Map();
function cached(key, make) {
  if (!geoCache.has(key)) {
    const geometry = make();
    geometry.userData.shared = true;
    geoCache.set(key, geometry);
  }
  return geoCache.get(key);
}
const box = (w, h, d) => cached(`b${w},${h},${d}`, () => new THREE.BoxGeometry(w, h, d));
const cyl = (rt, rb, h, s = 14) => cached(`c${rt},${rb},${h},${s}`, () => new THREE.CylinderGeometry(rt, rb, h, s));
const sphere = (r, ws = 14, hs = 10) => cached(`s${r},${ws},${hs}`, () => new THREE.SphereGeometry(r, ws, hs));
const torus = (r, t, rs = 8, ts = 24, arc = Math.PI * 2) => cached(`t${r},${t},${rs},${ts},${arc}`, () => new THREE.TorusGeometry(r, t, rs, ts, arc));
const octa = (r) => cached(`o${r}`, () => new THREE.OctahedronGeometry(r));
const lathe = (key, points, segments = 16) => cached(`l${key}`, () => new THREE.LatheGeometry(points.map(([x, y]) => new THREE.Vector2(x, y)), segments));

const matCache = new Map();
function material(key, make) {
  if (!matCache.has(key)) {
    const m = make();
    m.userData.shared = true;
    matCache.set(key, m);
  }
  return matCache.get(key);
}
const std = (key, params) => material(key, () => new THREE.MeshStandardMaterial(params));
const basic = (key, params) => material(key, () => new THREE.MeshBasicMaterial(params));

const textureCache = new Map();
function canvasTexture(key, width, height, draw) {
  if (!textureCache.has(key)) {
    const canvas = document.createElement('canvas');
    canvas.width = width; canvas.height = height;
    draw(canvas.getContext('2d'), width, height);
    const texture = new THREE.CanvasTexture(canvas);
    texture.encoding = THREE.sRGBEncoding;
    texture.anisotropy = 4;
    textureCache.set(key, texture);
  }
  return textureCache.get(key);
}

function mesh(geometry, mat, x = 0, y = 0, z = 0, castShadow = false) {
  const m = new THREE.Mesh(geometry, mat);
  m.position.set(x, y, z);
  m.castShadow = castShadow;
  return m;
}

export class PropLibrary {
  constructor({ woodMat, darkWoodMat, brassMat, paintingTexes, createDoorTexture }) {
    this.woodMat = woodMat;
    this.darkWoodMat = darkWoodMat;
    this.brassMat = brassMat;
    this.paintingTexes = paintingTexes;
    this.createDoorTexture = createDoorTexture;
    this.gilt = std('gilt', { color: 0xb88a3a, metalness: 0.75, roughness: 0.34, emissive: 0x20140a, emissiveIntensity: 0.4 });
    // Three.js r128 reads hex colours as linear light, so they render much paler than they look here.
    this.lightWood = std('lightWood', { color: 0x170b06, roughness: 0.62, metalness: 0.05 });
    this.glass = std('glass', { color: 0xcfe8ff, transparent: true, opacity: 0.55, roughness: 0.05, metalness: 0.1, emissive: 0x2a3a4a, emissiveIntensity: 0.5 });
    this.lampGlow = basic('lampGlow', { color: 0xffd98a });
    this.candleWax = std('candleWax', { color: 0xf2e8d0, roughness: 0.8, emissive: 0x1a150c, emissiveIntensity: 0.35 });
    this.ceramic = std('ceramic', { color: 0xd8cdb8, roughness: 0.28, metalness: 0.05, emissive: 0x15110d, emissiveIntensity: 0.3 });
    this.deepBlue = std('deepBlue', { color: 0x1d3a5c, roughness: 0.25, metalness: 0.1, emissive: 0x050a12, emissiveIntensity: 0.4 });
    this.terracotta = std('terracotta', { color: 0x48190a, roughness: 0.85, emissive: 0x1a0c06, emissiveIntensity: 0.3 });
    this.soil = std('soil', { color: 0x21160f, roughness: 1 });
    this.leaf = std('leaf', { color: 0x0e2a0c, roughness: 0.65, emissive: 0x0a1a0a, emissiveIntensity: 0.5, side: THREE.DoubleSide });
    this.cloth = std('cloth', { color: 0x2a0509, roughness: 0.96, emissive: 0x1a0609, emissiveIntensity: 0.35 });
    this.darkBrass = std('darkBrass', { color: 0x8a6a2a, metalness: 0.8, roughness: 0.4, emissive: 0x1a1006, emissiveIntensity: 0.3 });
    this.mirror = std('mirror', { color: 0x9aa8b0, metalness: 0.92, roughness: 0.08, emissive: 0x10161a, emissiveIntensity: 0.5 });
    this.dark = std('darkTrim', { color: 0x120c09, roughness: 0.7 });
  }

  /** Cached materials can be outside the scene when a renderer setting changes, so they are flagged here. */
  refreshMaterials() {
    matCache.forEach((mat) => { mat.needsUpdate = true; });
  }

  /** Two-door wardrobe, front toward +z. Footprint 1.85 wide x 1.25 deep (same as the collider). */
  wardrobe() {
    const modelled = copyPiece('wardrobe');
    if (modelled) return modelled;
    const g = new THREE.Group();
    g.add(mesh(box(1.95, 0.18, 1.32), this.darkWoodMat, 0, 0.09, 0, true));
    g.add(mesh(box(1.85, 3.0, 1.2), this.darkWoodMat, 0, 1.68, 0, true));
    g.add(mesh(box(2.0, 0.12, 1.34), this.woodMat, 0, 3.24, 0));
    g.add(mesh(box(2.1, 0.1, 1.42), this.woodMat, 0, 3.35, 0));
    g.add(mesh(box(1.9, 0.08, 1.3), this.darkWoodMat, 0, 3.44, 0));
    g.add(mesh(box(2.04, 0.06, 1.38), this.gilt, 0, 3.3, 0));
    for (const dx of [-0.45, 0.45]) {
      g.add(mesh(box(0.84, 2.8, 0.06), this.woodMat, dx, 1.68, 0.62));
      // Raised panels with a thin gilt frame give the doors depth.
      for (const [py, ph] of [[2.38, 0.95], [1.14, 1.35]]) {
        g.add(mesh(box(0.66, ph, 0.025), this.lightWood, dx, py, 0.665));
        g.add(mesh(box(0.7, ph + 0.04, 0.012), this.gilt, dx, py, 0.655));
      }
    }
    g.add(mesh(box(0.025, 2.8, 0.05), this.dark, 0, 1.68, 0.64));
    for (const dx of [-0.07, 0.07]) {
      g.add(mesh(cyl(0.016, 0.016, 0.24, 8), this.brassMat, dx, 1.66, 0.72));
      g.add(mesh(box(0.05, 0.16, 0.012), this.brassMat, dx, 1.9, 0.7));
    }
    g.add(mesh(box(0.035, 0.055, 0.012), this.dark, 0, 1.52, 0.7));
    return g;
  }

  /** Chest of drawers (front +z). `variant` picks what stands on top. Returns { group, topDrawer }. */
  dresser(variant = 0) {
    const modelled = copyPiece('dresser');
    if (modelled) {
      this.dresserTop(modelled, variant);
      return { group: modelled };
    }
    const group = new THREE.Group();
    for (const sx of [-0.95, 0.95]) for (const sz of [-0.4, 0.4]) {
      group.add(mesh(cyl(0.05, 0.035, 0.2, 10), this.darkWoodMat, sx, 0.1, sz));
    }
    group.add(mesh(box(2.1, 0.98, 0.98), this.woodMat, 0, 0.69, 0, true));
    group.add(mesh(box(2.26, 0.07, 1.1), this.darkWoodMat, 0, 1.2, 0));
    group.add(mesh(box(2.2, 0.04, 1.04), this.gilt, 0, 1.16, 0));
    for (const y of [0.4, 0.72]) {
      group.add(mesh(box(1.95, 0.28, 0.05), this.darkWoodMat, 0, y, 0.5));
      group.add(mesh(box(1.75, 0.18, 0.02), this.lightWood, 0, y, 0.53));
      for (const px of [-0.5, 0.5]) group.add(mesh(torus(0.035, 0.009, 6, 14), this.brassMat, px, y, 0.56));
    }
    const topDrawer = new THREE.Group();
    topDrawer.add(mesh(box(1.95, 0.28, 0.05), this.darkWoodMat, 0, 1.0, 0.5));
    topDrawer.add(mesh(box(1.75, 0.18, 0.02), this.lightWood, 0, 1.0, 0.53));
    topDrawer.add(mesh(box(1.8, 0.2, 0.5), this.dark, 0, 0.98, 0.22));
    for (const px of [-0.5, 0.5]) topDrawer.add(mesh(torus(0.035, 0.009, 6, 14), this.brassMat, px, 1.0, 0.56));
    group.add(topDrawer);
    this.dresserTop(group, variant);
    topDrawer.name = 'drawerTop';
    return { group };
  }

  dresserTop(group, variant) {
    const y = 1.235;
    const x = variant % 2 === 0 ? -0.72 : 0.72;
    if (variant % 3 === 0) group.add(this.tableLamp(x, y));
    else if (variant % 3 === 1) {
      const vase = this.vase(this.ceramic);
      vase.position.set(x, y, -0.05);
      group.add(vase);
    } else {
      const frame = new THREE.Group();
      frame.add(mesh(box(0.42, 0.52, 0.03), this.gilt, 0, 0.3, 0));
      frame.add(mesh(box(0.34, 0.44, 0.032), this.mirror, 0, 0.3, 0.004));
      frame.add(mesh(box(0.2, 0.03, 0.14), this.gilt, 0, 0.01, -0.08));
      frame.position.set(x, y, -0.25);
      frame.rotation.x = -0.12;
      group.add(frame);
    }
    // A small brass bell or candle pair on the opposite end.
    const candle = mesh(cyl(0.035, 0.04, 0.2, 10), this.candleWax, -x * 0.85, y + 0.1, 0.1);
    const holder = mesh(cyl(0.06, 0.08, 0.04, 10), this.brassMat, -x * 0.85, y + 0.02, 0.1);
    group.add(holder, candle);
  }

  tableLamp(x = 0, y = 0) {
    const g = new THREE.Group();
    const modelled = copyPiece('tablelamp');
    if (modelled) g.add(modelled);
    else {
      g.add(mesh(cyl(0.1, 0.12, 0.04, 14), this.brassMat, 0, 0.02, 0));
      g.add(mesh(cyl(0.03, 0.045, 0.3, 10), this.brassMat, 0, 0.19, 0));
      g.add(mesh(cyl(0.12, 0.2, 0.26, 16), this.lampGlow, 0, 0.45, 0));
    }
    const halo = createHalo(0xffb866, 1.1, 0.45);
    halo.position.set(0, 0.45, 0.02);
    g.add(halo);
    g.position.set(x, y, 0);
    return g;
  }

  vase(bodyMat) {
    const modelled = copyPiece('vase');
    if (modelled) return modelled;
    const g = new THREE.Group();
    const profile = [[0.001, 0], [0.09, 0.02], [0.13, 0.12], [0.15, 0.22], [0.1, 0.34], [0.05, 0.42], [0.06, 0.48], [0.075, 0.5]];
    g.add(mesh(lathe('vase', profile), bodyMat, 0, 0, 0, true));
    // Dried stems with seed heads.
    for (let i = 0; i < 5; i++) {
      const a = (i / 5) * Math.PI * 2;
      const stem = mesh(cyl(0.005, 0.005, 0.5, 5), this.darkBrass, 0, 0.7, 0);
      stem.position.set(Math.cos(a) * 0.03, 0.72, Math.sin(a) * 0.03);
      stem.rotation.set(Math.sin(a) * 0.3, 0, -Math.cos(a) * 0.3);
      const head = mesh(sphere(0.022, 6, 5), this.terracotta, Math.cos(a) * 0.14, 0.95, Math.sin(a) * 0.14);
      g.add(stem, head);
    }
    return g;
  }

  /** Crystal chandelier hanging from y = 0 down to roughly y = -1.15. Candle bulbs glow. */
  chandelier(crimson = false) {
    const g = new THREE.Group();
    const flame = basic(crimson ? 'flameRed' : 'flameWarm', { color: crimson ? 0xff4d5a : 0xffe29a });
    const modelled = copyPiece('chandelier');
    if (modelled) {
      modelled.traverse((part) => { if (crimson && part.isMesh && part.material.name.startsWith('glow')) part.material = flame; });
      return modelled;
    }
    g.add(mesh(cyl(0.2, 0.26, 0.06, 18), this.brassMat, 0, 0.03, 0));
    g.add(mesh(cyl(0.025, 0.025, 0.72, 8), this.brassMat, 0, -0.38, 0));
    g.add(mesh(sphere(0.12, 14, 10), this.brassMat, 0, -0.78, 0));
    g.add(mesh(torus(0.66, 0.05, 8, 28), this.brassMat, 0, -0.85, 0));
    g.children[g.children.length - 1].rotation.x = Math.PI / 2;
    const upper = mesh(torus(0.38, 0.035, 8, 22), this.brassMat, 0, -0.62, 0);
    upper.rotation.x = Math.PI / 2;
    g.add(upper);
    const arms = 8;
    for (let i = 0; i < arms; i++) {
      const a = (i / arms) * Math.PI * 2;
      const arm = mesh(cyl(0.014, 0.014, 0.64, 6), this.brassMat, Math.cos(a) * 0.33, -0.76, Math.sin(a) * 0.33);
      arm.rotation.set(Math.sin(a) * 1.15, 0, -Math.cos(a) * 1.15);
      g.add(arm);
      const cx = Math.cos(a) * 0.66, cz = Math.sin(a) * 0.66;
      g.add(mesh(cyl(0.05, 0.04, 0.04, 8), this.brassMat, cx, -0.8, cz));
      g.add(mesh(cyl(0.032, 0.032, 0.17, 8), this.candleWax, cx, -0.7, cz));
      g.add(mesh(sphere(0.045, 8, 6), flame, cx, -0.58, cz));
      // Crystal drop under each arm, with a longer one between arms.
      const drop = mesh(octa(0.05), this.glass, cx, -1.0, cz);
      drop.scale.y = 2.1;
      g.add(drop);
      const mid = ((i + 0.5) / arms) * Math.PI * 2;
      const longDrop = mesh(octa(0.04), this.glass, Math.cos(mid) * 0.5, -1.05, Math.sin(mid) * 0.5);
      longDrop.scale.y = 3;
      g.add(longDrop);
    }
    const centerDrop = mesh(octa(0.09), this.glass, 0, -1.02, 0);
    centerDrop.scale.y = 2.6;
    g.add(centerDrop);
    return g;
  }

  /** Wall sconce with a glass shade. +z points away from the wall. */
  sconce() {
    const g = new THREE.Group();
    const modelled = copyPiece('sconce');
    if (modelled) {
      const shine = createHalo(0xffb45a, 1.5, 0.5);
      shine.position.set(0, 0.17, 0.3);
      g.add(modelled, shine);
      return g;
    }
    g.add(mesh(box(0.2, 0.5, 0.04), this.darkWoodMat, 0, 0, 0));
    g.add(mesh(box(0.22, 0.52, 0.02), this.gilt, 0, 0, -0.01));
    const arm = mesh(torus(0.11, 0.014, 6, 14, Math.PI), this.brassMat, 0, -0.04, 0.11);
    arm.rotation.set(0, Math.PI / 2, 0);
    g.add(arm);
    g.add(mesh(cyl(0.065, 0.045, 0.05, 12), this.brassMat, 0, 0.02, 0.24));
    g.add(mesh(cyl(0.075, 0.1, 0.24, 14), this.lampGlow, 0, 0.17, 0.24));
    g.add(mesh(cyl(0.085, 0.085, 0.015, 14), this.brassMat, 0, 0.3, 0.24));
    const glow = createHalo(0xffb45a, 1.5, 0.5);
    glow.position.set(0, 0.17, 0.3);
    g.add(glow);
    return g;
  }

  /** Gilded picture frame with a canvas and a small brass title plate. */
  painting(variant) {
    const g = new THREE.Group();
    g.add(mesh(box(1.85, 1.45, 0.1), this.gilt, 0, 0, 0));
    g.add(mesh(box(1.66, 1.26, 0.12), this.darkWoodMat, 0, 0, 0));
    g.add(mesh(box(1.58, 1.18, 0.125), this.dark, 0, 0, 0));
    const canvas = mesh(new THREE.PlaneGeometry(1.52, 1.12), material(`paint${variant}`, () => new THREE.MeshStandardMaterial({ map: this.paintingTexes[variant], roughness: 0.55, emissive: 0x16110c, emissiveIntensity: 0.6 })), 0, 0, 0.066);
    g.add(canvas);
    for (const sx of [-1, 1]) for (const sy of [-1, 1]) g.add(mesh(box(0.14, 0.14, 0.13), this.gilt, sx * 0.9, sy * 0.7, 0.005));
    g.add(mesh(box(0.34, 0.07, 0.02), this.brassMat, 0, -0.83, 0.02));
    return g;
  }

  plainCasing(frame) {
    for (const sx of [-1, 1]) {
      frame.add(mesh(box(0.22, 3.55, 0.34), this.darkWoodMat, sx * 1.18, 1.775, 0));
      frame.add(mesh(box(0.1, 3.62, 0.42), this.woodMat, sx * 1.33, 1.81, 0));
      frame.add(mesh(box(0.05, 3.5, 0.44), this.gilt, sx * 1.405, 1.75, 0));
    }
    frame.add(mesh(box(2.68, 0.28, 0.38), this.darkWoodMat, 0, 3.58, 0));
    frame.add(mesh(box(3.0, 0.14, 0.5), this.woodMat, 0, 3.78, 0));
    frame.add(mesh(box(3.2, 0.08, 0.56), this.darkWoodMat, 0, 3.89, 0));
    frame.add(mesh(box(2.7, 0.04, 0.46), this.gilt, 0, 3.7, 0));
    frame.add(mesh(box(2.4, 0.04, 0.44), this.darkWoodMat, 0, 0.02, 0));
  }

  /** Door in a moulded casing. Returns { frame, pivot } like the original builder. */
  door(numStr, isBoss = false) {
    const frame = new THREE.Group();
    const casing = copyPiece('doorframe');
    if (casing) frame.add(casing);
    else this.plainCasing(frame);

    const pivot = new THREE.Group();
    pivot.position.set(-1.05, 0, 0);
    frame.add(pivot);
    if (numStr === null) return { frame, pivot };
    const leaf = copyPiece('doorleaf');
    if (leaf) {
      leaf.position.x = 1.05;
      pivot.add(leaf, this.numberPlate(numStr, isBoss));
      return { frame, pivot };
    }
    const tex = this.createDoorTexture(numStr, isBoss);
    const doorMaterial = new THREE.MeshStandardMaterial({ map: tex, roughness: 0.48, metalness: 0.12, emissive: 0x120a06, emissiveIntensity: 0.5 });
    doorMaterial.userData.disposeMap = true; // each door has its own number texture
    const doorMesh = new THREE.Mesh(box(2.1, 3.4, 0.16), doorMaterial);
    doorMesh.position.set(1.05, 1.7, 0);
    doorMesh.castShadow = true;
    pivot.add(doorMesh);
    pivot.add(mesh(box(1.7, 0.2, 0.02), this.brassMat, 1.05, 0.14, 0.09));
    for (const hy of [0.45, 1.7, 2.95]) pivot.add(mesh(cyl(0.032, 0.032, 0.18, 8), this.brassMat, 0.02, hy, 0.09));
    pivot.add(mesh(cyl(0.07, 0.07, 0.02, 14), this.brassMat, 1.9, 1.62, 0.09));
    pivot.children[pivot.children.length - 1].rotation.x = Math.PI / 2;
    pivot.add(mesh(box(0.1, 0.34, 0.015), this.brassMat, 1.9, 1.62, 0.09));
    pivot.add(mesh(sphere(0.075, 14, 10), this.brassMat, 1.9, 1.62, 0.16));
    pivot.add(mesh(box(0.05, 0.1, 0.015), this.brassMat, 1.9, 1.38, 0.09));
    return { frame, pivot };
  }

  numberPlate(numStr, isBoss) {
    const canvas = document.createElement('canvas');
    canvas.width = 256; canvas.height = 112;
    const ctx = canvas.getContext('2d');
    const shine = ctx.createLinearGradient(0, 0, 256, 112);
    [[0, '#f3d479'], [0.5, isBoss ? '#d06a3c' : '#c99b2e'], [1, '#8c6515']].forEach(([at, color]) => shine.addColorStop(at, color));
    ctx.fillStyle = shine; ctx.fillRect(0, 0, 256, 112);
    ctx.strokeStyle = '#4a3208'; ctx.lineWidth = 8; ctx.strokeRect(6, 6, 244, 100);
    ctx.fillStyle = '#170f04'; ctx.font = 'bold 74px "Cinzel", serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillText(numStr, 128, 60);
    const map = new THREE.CanvasTexture(canvas);
    map.encoding = THREE.sRGBEncoding;
    map.anisotropy = 4;
    const face = new THREE.MeshStandardMaterial({ map, roughness: 0.48, metalness: 0.12, emissive: 0x120a06, emissiveIntensity: 0.5 });
    face.userData.disposeMap = true; // each door has its own number
    const plate = new THREE.Mesh(box(1.0, 0.44, 0.05), face);
    plate.position.set(1.05, 2.62, 0.125);
    return plate;
  }

  /** The shut door behind the player, front toward +z. It has no number, so every room can share its parts. */
  entrance() {
    const { frame, pivot } = this.door(null);
    pivot.clear();
    const leaf = new THREE.Group();
    leaf.position.set(1.05, 0, 0);
    pivot.add(leaf);
    const modelled = copyPiece('doorleaf');
    if (modelled) { leaf.add(modelled); return frame; }
    leaf.add(mesh(box(2.1, 3.4, 0.16), this.woodMat, 0, 1.7, 0));
    for (const dx of [-0.48, 0.48]) for (const [py, ph] of [[2.45, 1.3], [0.95, 1.2]]) {
      leaf.add(mesh(box(0.78, ph, 0.02), this.gilt, dx, py, 0.082));
      leaf.add(mesh(box(0.72, ph - 0.06, 0.03), this.lightWood, dx, py, 0.084));
    }
    leaf.add(mesh(sphere(0.075, 14, 10), this.brassMat, 0.86, 1.62, 0.15));
    leaf.add(mesh(box(0.1, 0.34, 0.015), this.brassMat, 0.86, 1.62, 0.09));
    return frame;
  }

  /** Brass key resting on a surface; slowly spins and bobs. Includes the cool pickup glow. */
  keyPickup() {
    const g = new THREE.Group();
    const key = new THREE.Group();
    const bow = mesh(torus(0.1, 0.028, 8, 18), this.brassMat);
    bow.position.x = -0.18;
    const shaft = mesh(cyl(0.022, 0.022, 0.42, 8), this.brassMat, 0.1, 0, 0);
    shaft.rotation.z = Math.PI / 2;
    key.add(bow, shaft);
    for (let i = 0; i < 3; i++) key.add(mesh(box(0.045, 0.1 - i * 0.015, 0.03), this.brassMat, 0.22 - i * 0.065, -0.06, 0));
    key.rotation.z = -0.4;
    g.add(key);
    const halo = createHalo(0x7fd8ff, 0.9, 0.7);
    halo.position.y = 0.02;
    halo.userData.isGlow = false; // marks the key itself, so it stays on when lamp glow is turned off
    g.add(halo);
    const light = new RoomLight(0xffb45a, 1.1, 6);
    light.position.y = 0.2;
    g.add(light);
    const baseY = g.position.y;
    g.userData.tick = (t) => {
      key.rotation.y = t * 1.3;
      key.position.y = Math.sin(t * 2.2) * 0.035;
      halo.material.opacity = 0.55 + Math.sin(t * 4) * 0.15;
      void baseY;
    };
    return g;
  }

  // ---------- Decor ----------
  pottedPlant() {
    const modelled = copyPiece('plant');
    if (modelled) return modelled;
    const g = new THREE.Group();
    g.add(mesh(lathe('pot', [[0.001, 0], [0.16, 0], [0.22, 0.18], [0.25, 0.34], [0.23, 0.38]]), this.terracotta, 0, 0, 0, true));
    g.add(mesh(cyl(0.22, 0.22, 0.02, 14), this.soil, 0, 0.36, 0));
    const leafGeometry = cached('leaf', () => { const s = new THREE.SphereGeometry(1, 8, 6); s.scale(0.07, 0.5, 0.02); s.translate(0, 0.5, 0); return s; });
    for (let i = 0; i < 11; i++) {
      const a = (i / 11) * Math.PI * 2 + (i % 2) * 0.3;
      const leaf = new THREE.Mesh(leafGeometry, this.leaf);
      leaf.position.set(Math.cos(a) * 0.06, 0.38, Math.sin(a) * 0.06);
      leaf.rotation.set(Math.sin(a) * (0.5 + (i % 3) * 0.2), a, -Math.cos(a) * (0.5 + (i % 3) * 0.2));
      leaf.rotation.order = 'YXZ';
      leaf.scale.setScalar(1 + (i % 4) * 0.25);
      g.add(leaf);
    }
    return g;
  }

  armchair() {
    const modelled = copyPiece('armchair');
    if (modelled) return modelled;
    const g = new THREE.Group();
    for (const sx of [-0.38, 0.38]) for (const sz of [-0.34, 0.34]) g.add(mesh(cyl(0.04, 0.028, 0.24, 8), this.darkWoodMat, sx, 0.12, sz));
    g.add(mesh(box(0.92, 0.18, 0.86), this.darkWoodMat, 0, 0.3, 0, true));
    g.add(mesh(box(0.76, 0.16, 0.7), this.cloth, 0, 0.47, 0.03));
    const back = mesh(box(0.92, 0.78, 0.18), this.cloth, 0, 0.88, -0.36, true);
    back.rotation.x = -0.12;
    g.add(back);
    g.add(mesh(box(0.96, 0.1, 0.22), this.darkWoodMat, 0, 1.3, -0.4));
    for (const sx of [-0.48, 0.48]) {
      g.add(mesh(box(0.14, 0.34, 0.78), this.cloth, sx, 0.62, 0.02, true));
      g.add(mesh(box(0.16, 0.05, 0.8), this.darkWoodMat, sx, 0.8, 0.02));
    }
    return g;
  }

  sideTable() {
    const modelled = copyPiece('sidetable');
    if (modelled) return modelled;
    const g = new THREE.Group();
    g.add(mesh(cyl(0.26, 0.3, 0.05, 16), this.darkWoodMat, 0, 0.025, 0));
    g.add(mesh(cyl(0.045, 0.06, 0.58, 10), this.darkWoodMat, 0, 0.33, 0));
    g.add(mesh(cyl(0.38, 0.38, 0.05, 20), this.woodMat, 0, 0.64, 0, true));
    g.add(mesh(torus(0.38, 0.015, 6, 24), this.gilt, 0, 0.665, 0));
    g.children[g.children.length - 1].rotation.x = Math.PI / 2;
    return g;
  }

  seatingSet(withLamp = true) {
    const g = new THREE.Group();
    g.add(this.armchair());
    const table = this.sideTable();
    table.position.set(0.98, 0, 0.08);
    g.add(table);
    if (withLamp) g.add(this.tableLamp(0.98, 0.665));
    else {
      const vase = this.vase(this.deepBlue);
      vase.position.set(0.98, 0.665, 0.08);
      vase.scale.setScalar(0.8);
      g.add(vase);
    }
    return g;
  }

  floorLamp() {
    const g = new THREE.Group();
    const modelled = copyPiece('floorlamp');
    if (modelled) {
      const shine = createHalo(0xffb866, 1.9, 0.5);
      shine.position.set(0, 1.72, 0.05);
      g.add(modelled, shine);
      return g;
    }
    g.add(mesh(cyl(0.18, 0.22, 0.05, 16), this.brassMat, 0, 0.025, 0));
    g.add(mesh(cyl(0.022, 0.03, 1.5, 8), this.brassMat, 0, 0.78, 0));
    g.add(mesh(sphere(0.045, 8, 6), this.brassMat, 0, 1.2, 0));
    g.add(mesh(cyl(0.18, 0.3, 0.38, 18), this.lampGlow, 0, 1.72, 0));
    g.add(mesh(cyl(0.2, 0.2, 0.015, 18), this.brassMat, 0, 1.915, 0));
    const halo = createHalo(0xffb866, 1.9, 0.5);
    halo.position.set(0, 1.72, 0.05);
    g.add(halo);
    return g;
  }

  grandfatherClock() {
    const modelled = copyPiece('clock');
    if (modelled) {
      const swinging = modelled.getObjectByName('pendulum');
      const start = Math.random() * 6;
      modelled.userData.tick = (t) => { if (swinging) swinging.rotation.z = Math.sin(t * 2.6 + start) * 0.14; };
      return modelled;
    }
    const g = new THREE.Group();
    g.add(mesh(box(0.72, 0.16, 0.5), this.darkWoodMat, 0, 0.08, 0, true));
    g.add(mesh(box(0.6, 1.5, 0.4), this.woodMat, 0, 0.9, 0, true));
    g.add(mesh(box(0.66, 0.08, 0.44), this.gilt, 0, 1.68, 0));
    const hood = mesh(box(0.68, 0.62, 0.44), this.darkWoodMat, 0, 2.0, 0, true);
    g.add(hood);
    g.add(mesh(box(0.76, 0.1, 0.5), this.woodMat, 0, 2.36, 0));
    g.add(mesh(box(0.5, 0.1, 0.34), this.darkWoodMat, 0, 2.46, 0));
    const faceMat = material('clockFace', () => new THREE.MeshStandardMaterial({
      map: canvasTexture('clockFace', 128, 128, (ctx, w, h) => {
        ctx.fillStyle = '#e9dfc8'; ctx.beginPath(); ctx.arc(w / 2, h / 2, w / 2 - 2, 0, Math.PI * 2); ctx.fill();
        ctx.strokeStyle = '#2a1a0c'; ctx.lineWidth = 3; ctx.stroke();
        for (let i = 0; i < 12; i++) {
          const a = (i / 12) * Math.PI * 2;
          ctx.beginPath(); ctx.moveTo(w / 2 + Math.sin(a) * 48, h / 2 - Math.cos(a) * 48); ctx.lineTo(w / 2 + Math.sin(a) * 58, h / 2 - Math.cos(a) * 58);
          ctx.lineWidth = i % 3 === 0 ? 4 : 2; ctx.stroke();
        }
        ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(w / 2, h / 2); ctx.lineTo(w / 2 - 22, h / 2 - 22); ctx.stroke();
        ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(w / 2, h / 2); ctx.lineTo(w / 2 + 34, h / 2 - 8); ctx.stroke();
      }), roughness: 0.5, emissive: 0x201a10, emissiveIntensity: 0.5,
    }));
    const face = mesh(new THREE.CircleGeometry(0.25, 28), faceMat, 0, 2.0, 0.225);
    g.add(face);
    g.add(mesh(box(0.34, 1.1, 0.02), this.glass, 0, 0.9, 0.205));
    const pendulum = new THREE.Group();
    pendulum.position.set(0, 1.4, 0.15);
    pendulum.add(mesh(cyl(0.008, 0.008, 0.8, 5), this.brassMat, 0, -0.4, 0));
    pendulum.add(mesh(cyl(0.09, 0.09, 0.02, 18), this.brassMat, 0, -0.82, 0));
    pendulum.children[1].rotation.x = Math.PI / 2;
    g.add(pendulum);
    const phase = Math.random() * 6;
    g.userData.tick = (t) => { pendulum.rotation.z = Math.sin(t * 2.6 + phase) * 0.22; };
    return g;
  }

  consoleTable() {
    const g = new THREE.Group();
    g.add(mesh(box(1.5, 0.06, 0.42), this.woodMat, 0, 0.86, 0, true));
    g.add(mesh(box(1.56, 0.03, 0.46), this.gilt, 0, 0.83, 0));
    g.add(mesh(box(1.3, 0.1, 0.34), this.darkWoodMat, 0, 0.77, 0));
    for (const sx of [-0.65, 0.65]) g.add(mesh(cyl(0.035, 0.025, 0.82, 8), this.darkWoodMat, sx, 0.41, 0));
    g.add(mesh(box(1.3, 0.03, 0.3), this.darkWoodMat, 0, 0.22, 0));
    const vase = this.vase(this.ceramic);
    vase.position.set(-0.45, 0.89, 0);
    g.add(vase);
    g.add(this.tableLamp(0.45, 0.89));
    // Mirror above the console.
    g.add(mesh(box(1.1, 1.3, 0.05), this.gilt, 0, 1.8, -0.17));
    g.add(mesh(box(0.96, 1.16, 0.052), this.mirror, 0, 1.8, -0.165));
    return g;
  }

  rug(width, length) {
    const map = canvasTexture('rug', 256, 512, (ctx, w, h) => {
      ctx.fillStyle = '#4a1218'; ctx.fillRect(0, 0, w, h);
      ctx.strokeStyle = '#c9a24c'; ctx.lineWidth = 6; ctx.strokeRect(14, 14, w - 28, h - 28);
      ctx.strokeStyle = '#8b6a2c'; ctx.lineWidth = 3; ctx.strokeRect(30, 30, w - 60, h - 60);
      ctx.fillStyle = '#6a1c24';
      for (let y = 64; y < h - 64; y += 96) {
        ctx.save(); ctx.translate(w / 2, y + 40); ctx.rotate(Math.PI / 4);
        ctx.fillRect(-34, -34, 68, 68);
        ctx.strokeStyle = '#c9a24c'; ctx.lineWidth = 3; ctx.strokeRect(-34, -34, 68, 68);
        ctx.restore();
      }
    });
    const mat = material('rugMat', () => new THREE.MeshStandardMaterial({ map, roughness: 1, emissive: 0x100406, emissiveIntensity: 0.5 }));
    const rug = new THREE.Mesh(new THREE.PlaneGeometry(width, length), mat);
    rug.geometry.userData.shared = false;
    rug.rotation.x = -Math.PI / 2;
    rug.position.y = 0.035;
    rug.receiveShadow = true;
    return rug;
  }

  /** Furniture that the hallway planner asks for by name. */
  furniture(kind, variant = 0) {
    switch (kind) {
      case 'plant': return this.pottedPlant();
      case 'seating': return this.seatingSet(variant % 2 === 0);
      case 'floorlamp': return this.floorLamp();
      case 'clock': return this.grandfatherClock();
      default: return this.consoleTable();
    }
  }
}
