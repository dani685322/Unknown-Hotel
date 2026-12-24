// Playing together: lying on the floor until a teammate helps you up, and gestures. The rules are in core/teamwork.js.
// Added to the game's class.
import * as THREE from 'three';
import { RACE, holdBack } from './core/raceClock.js';
import { GESTURES, HEALTH_AFTER_HELP, HELP_SECONDS, MERCY_SECONDS, canWaitForHelp, downSeconds, stepDown, stepHelp } from './core/teamwork.js';
import { createFeel } from './core/cameraFeel.js';
import { fallen } from './core/smoothing.js';

const byId = (id) => document.getElementById(id);

export const teamMethods = {
  teammates() {
    const { multiplayer } = this;
    return [...multiplayer.remotePlayers.values()].map((av) => ({ av, hp: av.hp, room: av.roomNum, bot: av.id === multiplayer.botId }));
  },

  // ---------------------------------------------------------------- down
  /** Called when your health is gone. Returns true when you may wait for help; `end` is the end screen for later. */
  fallDown(end) {
    if (!canWaitForHelp({ inParty: Boolean(this.multiplayer.party), room: this.currentRoomNum }, this.teammates())) return false;
    this.timesFallen = (this.timesFallen ?? 0) + 1;
    this.down = { left: downSeconds(this.timesFallen), end, time: 0 };
    this.forgetCloset();
    this.dropErrand(); // what you carried lies beside you
    this.helping = null; // whoever is struck down helps nobody
    byId('help-bar').classList.add('hidden');
    byId('down-panel').classList.remove('hidden');
    byId('interact-prompt').classList.add('hidden');
    this.sound.playFall();
    return true;
  },

  /** While you lie there: the view from the floor, and the clock. */
  updateDown(dt) {
    const { down } = this;
    if (!down) return;
    down.time += dt;
    const sunk = down.sunk = fallen(down.time);
    this.camera.position.set(this.playerPos.x, this.camHeight + (0.34 - this.camHeight) * sunk, this.playerPos.z);
    const look = new THREE.Vector3(-Math.sin(this.yaw) * Math.cos(this.pitch), Math.sin(this.pitch) + 0.22 * sunk, -Math.cos(this.yaw) * Math.cos(this.pitch));
    this.camera.lookAt(this.camera.position.clone().add(look));
    this.camera.rotateZ(0.42 * sunk + Math.sin(down.time * 1.1) * 0.012);
    byId('down-time').textContent = String(Math.max(0, Math.ceil(down.left)));
    if (stepDown(down, dt, this.teammates().some(({ hp, bot }) => !bot && hp > 0)) === 'over') this.giveUp();
  },

  giveUp() {
    const { down } = this;
    if (!down) return;
    this.down = null;
    byId('down-panel').classList.add('hidden');
    if (document.pointerLockElement) document.exitPointerLock();
    this.showRunEndModal(down.end);
  },

  /** Forgets that you were down, without any end screen: for revives, new runs and the end of a party. */
  clearDown() {
    this.down = null;
    this.helping = null;
    byId('down-panel')?.classList.add('hidden');
    byId('help-bar')?.classList.add('hidden');
  },

  /** A teammate has helped you up. */
  getUp(name) {
    if (!this.down) return;
    const sunk = this.down.sunk ?? 0;
    this.clearDown();
    this.hp = HEALTH_AFTER_HELP;
    this.stamina = 60;
    this.isAlive = true;
    this.mercy = MERCY_SECONDS;
    this.camHeight = 0.5 - 0.16 * sunk; // the eyes come up from the floor, from where they lay
    (this.eyeSpring ??= {}).rising = true;
    (this.feel ??= createFeel()).roll = 0.42 * sunk; // and the head rights itself instead of snapping upright
    this.pitch = Math.min(1.4, this.pitch + 0.2 * sunk); // still looking where you looked from the floor
    // What caught you must not stand on you when you get up.
    if (this.rushEntity) { this.disposeEntityMesh(this.rushEntity.mesh); this.rushEntity = null; }
    if (this.race) { holdBack(this.race, this.playerPos.z + RACE.room); this.tellRace(true, this.playerPos.z + RACE.room); }
    this.keepClearOfMonsters();
    this.sound.playPickupChime();
    this.showBanner(`✨ ${name} helped you up. Stay together!`);
    this.updateHUD();
  },

  // ---------------------------------------------------------------- helping
  /** Fallen teammates close by, as things that E can be used on. */
  fallenTeammates() {
    if (!this.multiplayer.party || this.helping || this.unrolling) return []; // one pair of hands: the bar below is shared with unrolling a carpet
    return this.teammates().filter(({ av }) => av.hp <= 0 && av.downed > 0 && av.group.visible).map(({ av }) => ({
      type: 'fallen', reach: 2.9, worldPos: new THREE.Vector3(av.group.position.x, 0.7, av.group.position.z),
      title: `Help ${av.name} up`, desc: `${av.downed} seconds left. Stay close and keep still`,
      onInteract: () => {
        this.helping = { id: av.id, time: 0 };
        byId('help-bar').classList.remove('hidden');
        byId('help-name').textContent = `Helping ${av.name} up`;
        this.multiplayer.broadcast({ type: 'gesture', clip: 'use' });
      },
    }));
  },

  updateHelping(dt) {
    this.mercy = Math.max(0, (this.mercy ?? 0) - dt);
    const { helping } = this;
    if (!helping) return;
    const av = this.multiplayer.remotePlayers.get(helping.id);
    const { forward, backward, left, right } = this.moveState;
    const state = stepHelp(helping, dt, {
      distance: av ? Math.hypot(av.group.position.x - this.playerPos.x, av.group.position.z - this.playerPos.z) : Infinity,
      moving: forward || backward || left || right, stillDown: Boolean(av && av.hp <= 0 && av.downed > 0),
    });
    byId('help-fill').style.width = `${Math.min(100, (helping.time / HELP_SECONDS) * 100)}%`;
    if (state === 'helping') return;
    this.helping = null;
    byId('help-bar').classList.add('hidden');
    if (state !== 'done') return;
    this.multiplayer.broadcast({ type: 'helpUp', target: av.id });
    if (this.multiplayer.mode === 'host') this.keepHunterClear?.(av.group.position); // the leader steers the hunter, and never hears his own word
    av.downed = 0;
    this.sound.playPickupChime();
    this.award('helping_hand');
    this.showBanner(`✨ ${av.name} is back on their feet.`);
  },

  // ---------------------------------------------------------------- gestures
  toggleGestures(open = byId('gesture-list').classList.contains('hidden')) {
    const list = byId('gesture-list');
    if (open && !list.children.length) {
      list.append(...GESTURES.map(({ name }, i) => {
        const row = document.createElement('li');
        const key = document.createElement('kbd');
        key.textContent = String(i + 1);
        row.append(key, document.createTextNode(name));
        return row;
      }));
    }
    list.classList.toggle('hidden', !open);
    this.gesturesOpen = open;
  },
  makeGesture(clip) {
    this.toggleGestures(false);
    const gesture = GESTURES.find((one) => one.clip === clip);
    if (!gesture) return;
    this.multiplayer.broadcast({ type: 'gesture', clip });
    this.showBanner(this.multiplayer.remotePlayers.size ? `You: ${gesture.name}` : `You: ${gesture.name}. Nobody is there to see it.`, 1600);
  },
};

export function installTeamwork(GameClass) {
  Object.assign(GameClass.prototype, teamMethods);
}
