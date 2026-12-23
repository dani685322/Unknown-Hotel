// The Concierge in the Long Corridor: what you see and hear of him. His rules are in conciergeRules.js.
// Every player of a party meets their own; whoever opens the door at the end frees the others. Added to the game's class.
import * as THREE from 'three';
import { createCreature } from './monsterModels.js';
import { RoomLight } from '../graphics/LightPool.js';
import { createHalo } from '../graphics/Glow.js';
import { CONCIERGE, conciergeStep } from './conciergeRules.js';
import { share } from '../core/smoothing.js';

const LANTERN = new THREE.Vector3(0, -0.415, 0); // the flame, seen from the ring he holds the lantern by
const ADVICE = 'Always walk away from the Concierge. When his bell rings twice he is on your other side: turn round at once.';

export const conciergeMethods = {
  /** Called when the party reaches the Long Corridor. */
  meetConcierge(room) {
    this.clearConcierge();
    const creature = createCreature('concierge');
    const mesh = new THREE.Group();
    mesh.add(creature.mesh);
    mesh.visible = false;
    const light = new RoomLight(0x6fb4ff, 0, 11);
    light.priority = 6;
    light.position.copy(LANTERN);
    const flame = createHalo(0x7fc0ff, 1.3, 0.9);
    flame.material.fog = false; // his light is seen through the mist
    flame.userData.isGlow = false;
    flame.position.copy(LANTERN);
    (creature.mesh.getObjectByName('lantern') ?? mesh).add(light, flame);
    this.scene.add(mesh);
    this.conciergeEntity = { id: this.nextEntityId('concierge'), mesh, creature, light, flame, room, state: {}, hits: 0, hum: 0 };
  },
  clearConcierge() {
    if (!this.conciergeEntity) return;
    this.disposeEntityMesh(this.conciergeEntity.mesh);
    this.conciergeEntity = null;
  },
  /** While he is about, the mist lets nobody run. */
  conciergeHolds() {
    const mode = this.conciergeEntity?.state.mode;
    return mode === 'ahead' || mode === 'behind';
  },

  updateConcierge(dt) {
    const c = this.conciergeEntity;
    if (!c) return;
    const { origin, length } = c.room;
    const depth = origin.z - this.playerPos.z;
    if (depth < 0 || depth > length) { // not in his corridor
      if (this.conciergeHolds()) { Object.assign(c.state, { mode: 'waiting', rest: CONCIERGE.rests }); c.mesh.visible = false; }
      return;
    }
    const event = conciergeStep(c.state, dt, { depth, length });
    const { mode, at } = c.state;
    if (event) this.conciergeDoes(event);
    if (!this.conciergeEntity) return;
    const there = mode === 'ahead' || mode === 'behind' || mode === 'bowing' || c.leaving > 0;
    c.leaving = Math.max(0, (c.leaving ?? 0) - dt);
    c.mesh.visible = there;
    // He comes out of the mist: his light first, then the rest of him.
    c.shown = (c.shown ?? 0) + ((there && !(c.leaving > 0 && mode === 'waiting') ? 1 : 0) - (c.shown ?? 0)) * share(dt, 5);
    c.light.intensity = 2.6 * c.shown * (0.9 + 0.1 * Math.sin(performance.now() * 0.009));
    c.flame.material.opacity = 0.95 * c.shown;
    if (!there) return;
    if (mode !== 'waiting') c.mesh.position.set(c.mesh.position.x + (this.playerPos.x * 0.5 - c.mesh.position.x) * share(dt, 0.8), 0, origin.z - at);
    const facing = Math.atan2(this.playerPos.x - c.mesh.position.x, this.playerPos.z - c.mesh.position.z);
    const turn = facing - c.mesh.rotation.y;
    c.mesh.rotation.y += Math.atan2(Math.sin(turn), Math.cos(turn)) * share(dt, 9);
    c.creature.update(dt);
    // A low note that swells as he comes near: you hear him behind you.
    c.hum -= dt;
    if (c.hum <= 0 && mode !== 'bowing') { c.hum = 0.42; this.sound.playGlide?.(Math.max(0, 1 - Math.abs(depth - at) / 14)); }
  },

  conciergeDoes(event) {
    const c = this.conciergeEntity;
    if (event === 'appears' || event === 'turns') {
      c.mesh.position.x = this.playerPos.x * 0.3;
      c.mesh.position.z = c.room.origin.z - c.state.at;
      c.mesh.rotation.y = Math.atan2(this.playerPos.x - c.mesh.position.x, this.playerPos.z - c.mesh.position.z);
      c.shown = 0.25;
      c.creature.play(event === 'turns' ? 'turn' : 'ring', { fade: 0.05, next: 'glide' });
      if (event === 'appears') {
        this.sound.playConciergeBell(1, 0.3); // when his finger touches the button
        if (!c.told) this.showBanner('⚡ “This way is closed.” Walk away from the blue light, and turn round whenever the bell rings twice!', 5200);
        c.told = true;
      } else {
        this.sound.playConciergeBell(2);
        this.turnRound(c.state.mode === 'ahead');
      }
    } else if (event === 'touches') {
      c.leaving = 0;
      c.hits += 1;
      if (this.godmode) return;
      if (this.tryCrucifixBanish('the Concierge')) { this.sendOff('conciergeEntity', 'concierge'); return; }
      this.sound.playScare('concierge');
      this.triggerJumpscareVisual('concierge');
      this.screenShake = 0.3;
      this.damagePlayer(CONCIERGE.damage, 'The Concierge', ADVICE);
    } else if (event === 'loses') {
      c.leaving = 0.4;
      this.sound.playConciergeBell(1);
      this.showBanner('🔔 The blue light has gone out. Walk on.', 2400);
    } else if (event === 'bows') {
      c.creature.play('bow', { fade: 0.15 });
      this.sound.playConciergeBell(1);
      this.showBanner('🔔 “After you.” The Concierge lets you pass.', 3600);
      if (!c.hits) this.award('after_you');
    } else if (event === 'leaves') c.leaving = 0.6;
  },

  /** An arrow that wheels round, for whoever plays without sound. */
  turnRound(toEntrance) {
    let sign = document.getElementById('turn-sign');
    if (!sign) {
      sign = document.createElement('div');
      sign.id = 'turn-sign';
      sign.setAttribute('role', 'status');
      sign.innerHTML = '<svg viewBox="0 0 64 64" aria-hidden="true"><path d="M14 34a19 19 0 1 0 7-15" fill="none" stroke="currentColor" stroke-width="6" stroke-linecap="round"/><path d="M24 6 18 21l16 2z" fill="currentColor"/></svg><b></b>';
      document.body.append(sign);
    }
    sign.querySelector('b').textContent = 'Turn round';
    sign.dataset.way = toEntrance ? 'back' : 'on';
    sign.classList.remove('is-shown');
    void sign.offsetWidth; // starts the animation again
    sign.classList.add('is-shown');
  },
};
