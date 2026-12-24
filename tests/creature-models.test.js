import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { SEND_OFF } from '../src/entities/monsterModels.js';
import { AVATAR_ACTIONS } from '../src/entities/avatarMoves.js';

/** Reads the description part of a .glb file, which lists its nodes, meshes and animations. */
function describe(name) {
  const file = readFileSync(new URL(`../src/assets/creatures/${name}.glb`, import.meta.url));
  assert.equal(file.toString('ascii', 0, 4), 'glTF', name);
  return { bytes: file.length, ...JSON.parse(file.toString('utf8', 20, 20 + file.readUInt32LE(12))) };
}

const biped = ['root', 'pelvis', 'spine', 'body', 'head', 'leftArm', 'rightArm', 'leftLeg', 'rightLeg'];
const joints = ['leftForearm', 'rightForearm', 'leftShin', 'rightShin'];
/** clips: what the game plays. later: made already, but nothing plays them yet. */
const CREATURES = {
  rosace: { clips: ['fly', 'scream', 'banish'], nodes: ['root', 'body', 'rose', 'mill', 'hook', 'petal_1', 'petal_8'] },
  girandole: { clips: ['fly', 'scream', 'banish'], nodes: ['root', 'head', 'shards', 'candle_1', 'candle_2', 'candle_3', 'candle_4'] },
  latchling: { clips: ['swing', 'tighten', 'bite', 'flee'], nodes: ['root', 'keys', 'body', 'head', 'arm_left', 'arm_right'] },
  eyes: { clips: ['hang', 'descend', 'turn', 'banish'], nodes: ['root', 'frame', 'drops', 'eye_0', 'eye_8'] },
  figure: { clips: ['prowl', 'charge', 'listen', 'grab', 'banish'], nodes: [...biped, ...joints] },
  latchkey: { clips: ['roll', 'rattle', 'gather', 'grab', 'banish'], nodes: ['root', 'ring', 'plate', 'keys_0', 'keys_7'] },
  timothy: { clips: ['tick', 'run', 'hop', 'caught'], nodes: ['root', 'body', 'cap', 'needle_1', 'needle_6', 'thread'] },
  dupe: { clips: ['wait'], nodes: ['root', 'stack', 'door_1', 'door_5'] },
  hide: { clips: ['knock', 'ask', 'hold'], nodes: ['root', 'coats_left', 'coats_right', 'post', 'hand_left', 'hand_right'] },
  porter: { clips: ['walk', 'notice', 'rush', 'grab', 'banish'], nodes: ['root', 'head'] },
  linen: { clips: ['crawl', 'listen', 'drop', 'grab', 'banish'], nodes: ['root', 'head'] },
  sitter: { clips: ['pose_1', 'pose_2', 'pose_3', 'pose_4', 'grab', 'banish'], nodes: ['root', 'head'] },
  clatter: { clips: ['fly', 'scream', 'banish'], nodes: ['root'] },
  stoker: { clips: ['prowl', 'charge', 'listen', 'grab', 'banish'], nodes: ['root'] },
  livery: { clips: ['march', 'ring', 'knock', 'grab', 'banish'], nodes: ['root', 'head', 'clapper', 'sleeve_left', 'sleeve_right'] },
  concierge: { clips: ['glide', 'ring', 'turn', 'bow', 'grab'], later: ['wait_2'], nodes: ['hover', 'spine'] },
  explorer: { clips: ['idle', 'walk', 'run', 'sneak', 'crouch', 'scared', 'use', 'wave', 'fall', 'beckon', 'point', 'shush', 'cheer', 'dance', 'help', 'downed', 'getup'], later: ['closet_in', 'closet_out', 'search', 'pickup', 'hide_shiver'], nodes: [...biped, 'lantern'] },
  drizzle: { clips: ['hang', 'open', 'rain', 'close', 'scatter'], nodes: ['root', 'umbrella_1', 'canopy_1', 'shaft_1', 'umbrella_7', 'canopy_7'] },
  wakeup: { clips: ['hop', 'ring', 'settle', 'burst'], nodes: ['root', 'body', 'bell_left', 'bell_right', 'hammer', 'hand_hour', 'hand_minute', 'label', 'foot_left', 'foot_right'] },
  runner: { clips: ['creep', 'chase', 'tuck', 'unroll'], nodes: ['root', 'roll', 'tassels_left', 'tassels_right', 'tongue', 'tongue_10', 'tail'] },
  auditor: { clips: ['walk', 'count', 'charge', 'bow', 'banish'], nodes: ['root', 'body', 'lamp', 'keys', 'keys_2', 'crank', 'drawer', 'paper', 'leg_1', 'leg_8'] },
  turnkey: { clips: ['gather', 'run', 'rattle', 'grab', 'banish'], nodes: ['root', 'chest', 'head', 'keyhole', ...joints] },
  hush: { clips: ['prowl', 'listen', 'charge', 'grab', 'banish'], nodes: ['root', 'body', 'head', 'horn', ...joints] },
};

for (const [name, expected] of Object.entries(CREATURES)) {
  test(`${name} has every animation and moving part the game uses`, () => {
    const model = describe(name);
    assert.deepEqual(model.animations.map((clip) => clip.name).sort(), [...expected.clips, ...(expected.later ?? [])].sort());
    const nodes = model.nodes.map((node) => node.name);
    for (const node of expected.nodes) assert.ok(nodes.includes(node), `${node} is missing`);
    assert.ok(model.bytes < 1_200_000, 'small enough to load quickly');
    if (name === 'auditor') assert.ok(model.materials.some((material) => material.name === 'glow-auditor'), 'an eyeshade the game can light');
    if (name === 'explorer') assert.ok(model.materials.some((material) => material.name === 'accent'), 'coat colour per player');
  });
}

test('one-shot clips last as long as the game waits for them', () => {
  const seconds = (file, clip) => {
    const { animations, accessors } = describe(file);
    return Math.max(...animations.find(({ name }) => name === clip).samplers.map(({ input }) => accessors[input].max[0]));
  };
  const files = { rush: 'rosace', ambush: 'girandole', eyes: 'eyes', screech: 'latchling', seek: 'latchkey', figure: 'figure', porter: 'porter', linen: 'linen', sitter: 'sitter', concierge: 'concierge', clatter: 'clatter', stoker: 'stoker', livery: 'livery', drizzle: 'drizzle', runner: 'runner', auditor: 'auditor', turnkey: 'turnkey' };
  for (const [kind, send] of Object.entries(SEND_OFF)) assert.ok(Math.abs(seconds(files[kind], send.clip) - send.seconds) < 0.05, kind);
  for (const [clip, length] of Object.entries(AVATAR_ACTIONS)) assert.ok(Math.abs(seconds('explorer', clip) - length) < 0.05, clip);
});

test('heads and arms sit above the hips, not at the floor', () => {
  // Blender drops animated parts to zero outside their clips; the rest pose must survive the export.
  for (const name of ['figure', 'explorer']) {
    const { nodes } = describe(name);
    const parentOf = new Map(nodes.flatMap((node, i) => (node.children ?? []).map((child) => [child, i])));
    const height = (part) => {
      let total = 0;
      for (let i = nodes.findIndex((node) => node.name === part); i !== undefined; i = parentOf.get(i)) total += nodes[i].translation?.[1] ?? 0;
      return total;
    };
    assert.ok(height('leftLeg') > 0.5, `${name} hips`);
    assert.ok(height('leftArm') > height('leftLeg') + 0.3, `${name} shoulders`);
    assert.ok(height('head') > height('leftLeg') + 0.4, `${name} neck`);
  }
});
