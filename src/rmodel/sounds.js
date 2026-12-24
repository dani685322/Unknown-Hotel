// Every sound the game can make, by name, and what to call for it. Pure: it is handed the sound modules, the game's tables and the text of
// the audio files, so that tests can hand it the real ones. sounddesk.js plays what stands here. Nothing has to be added here for a new
// play... method, room, mood or voice: it shows up by itself. What is written down is only how to show the sounds that take a choice.
import { playerWords, prettify, soundName } from './names.js';

// ---------------------------------------------------------------- tables that the audio files keep to themselves, read from their text
const block = (source, start) => new RegExp(`${start} = \\{([\\s\\S]*?)\\n\\s*\\};`).exec(String(source))?.[1] ?? '';
const found = (text, pattern) => [...String(text).matchAll(pattern)].map((match) => match[1]);

export const moodKeys = (engine) => found(block(engine, 'const moods'), /(\w+): \[/g);
export const musicKeys = (hotel) => [...found(block(hotel, 'const MOODS'), /^ {2}(\w+): \{/gm), ...found(hotel, /^MOODS\.(\w+) = \{/gm)];
export const voiceKeys = (monsters) => found(/const LOUDNESS = \{([^}]*)\}/.exec(String(monsters))?.[1], /(\w+):/g);
export const scareKeys = (monsters) => found(block(monsters, 'const SCARES'), /^ {2}(\w+): \{/gm);

/** The little sounds of the rooms have no names once the code is packed, so they are told apart by where the text of ROOM_SOUNDS puts them. */
export function littleSounds(source, ROOM_SOUNDS) {
  const names = new Map();
  const zip = (tuples, list) => found(list, /\[(\w+),/g).forEach((name, i) => { if (tuples?.[i]) names.set(tuples[i][0], name); });
  zip(ROOM_SOUNDS.standard, /const HALL = (\[\[.*?\]\]);/.exec(String(source))?.[1]);
  for (const [, key, list] of block(source, 'export const ROOM_SOUNDS').matchAll(/(\w+): (\[\[.*?\]\])/g)) zip(ROOM_SOUNDS[key], list);
  return names;
}

/** What stands above a play... method in the audio files, as its description. */
export function describe(audio) {
  const about = new Map();
  for (const source of Object.values(audio)) {
    for (const [, comment, name] of String(source).matchAll(/\/\*\*((?:(?!\*\/)[\s\S])*)\*\/\s*(play\w+)\s*\(/g)) about.set(name, comment.replace(/\s*\n\s*\*?\s*/g, ' ').trim());
  }
  return about;
}

// ---------------------------------------------------------------- how to show the methods that take a choice
const HANDLED = new Set(['playTheme', 'playCall', 'playScare', 'playFootstep', 'playHeldLight']); // shown in other ways below
const TITLES = { playWatcher: 'Somebody at the window', playHunterStep: 'Hunter: footfall', playFall: 'You fall', playBreath: 'Your breath', playWake: 'The Night Lamp wakes you', playGravel: 'A step on gravel' };
/** method → [[what is added to its name, what it is called with]] */
const VARIANTS = {
  playDrawerSlide: [['opening', [true]], ['shutting', [false]]],
  playCloset: [['climbing in', [true]], ['climbing out', [false]]],
  playClosetFar: [['a friend, near you', [1]]],
  playChair: [['sitting down', [true]], ['getting up', [false]]],
  playLighter: [['on', [true]], ['off', [false]]],
  playTorch: [['on', [true]], ['off', [false]]],
  playBoxDoor: [['opening', [true]], ['shutting', [false]]],
  playReceiver: [['lifted', [true]], ['put down', [false]]],
  playSqueak: [['rolling', [1, false]], ['the wheel locks', [1, true]]],
  playThunder: [['close by', [1]], ['far away', [0.34]]],
  playWakeupTick: [[null, [1, false]], ['the tock', [1, true]]],
  playWakeupClang: [[null, [1, false]], ['in water', [1, true]]],
  playConciergeBell: [['once', [1]], ['twice', [2]]],
  playAuditorBell: [[null, [1, 0]], ['higher, a fuller bill', [1, 9]]],
  playClockStrike: [['six strokes', [6, 0.9]], ['midnight', [12, 0.5]]],
  playIndoorRain: [['in the hall', [4, false]], ['under the umbrellas', [4, true]]],
  playComingIn: [[null, [4.6]]],
  playChuteFall: [[null, [0.62]]],
  playGasHiss: [[null, [0.8]]],
  playSteam: [[null, [1, 1.9]]],
  playDrop: [[null, [1]]],
};
/** What has to happen when a sound of more than a moment is stopped. */
const ENDS = {
  playComingIn: (e) => e.stopArrival(),
  playChuteFall: (e) => e.stopArrival(),
  playLiftDown: (e) => e.stopLiftDown(),
  playIndoorRain: (e) => { e.indoorRain?.stop(); e.indoorRain = null; },
};

const PLACE_WORDS = {
  standard: 'Hallway', locked: 'Locked room', dupe: 'Hall with two doors', reception: 'Reception', dark: 'Dark room', service: 'Service passage', scullery: 'Scullery passage',
  linenway: 'Linen passage', landing: 'Landing', salon: 'Salon', cellar: 'The Cellars', chase: 'The chase', finale: 'The Power House', checkout: 'Lobby in the morning',
};
const slug = (text) => text.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');

/** Silences what a room mood leaves running: the low hum and the hiss behind it. */
export function quiet(e) {
  if (e.ambientGain) {
    e.ambientGain.gain.cancelScheduledValues(e.ctx.currentTime);
    e.ambientGain.gain.setTargetAtTime(0, e.ctx.currentTime, 0.05);
  }
  if (e.air) {
    e.setAir(1500, 0);
    e.air.gain.gain.setTargetAtTime(0, e.ctx.currentTime, 0.08); // the game lets it die away slowly; Stop should be heard to stop
  }
}

/**
 * modules: [[group, object with methods]]. audio: { '../audio/x.js': its text }. rooms: { ROOM_SOUNDS, CALL_SOUNDS }. FLOORS: footsteps.
 * An entry: { id, name, group, sub, about, loop?, seconds?, options?, begin?(engine, options), play?, tick?, end? }.
 */
export function soundEntries({ Engine, modules, audio, ROOM_SOUNDS, CALL_SOUNDS, FLOORS, residents, items, special = {}, depths = {}, places = {}, voicePanel = null }) {
  const source = (name) => audio[Object.keys(audio).find((key) => key.endsWith(`/${name}.js`))] ?? '';
  const words = playerWords(residents, items);
  const about = describe(audio);
  const resident = (id) => words.get(id) ?? prettify(id);
  const place = (key) => depths[key]?.name ?? special[key]?.subtitle ?? places[key] ?? PLACE_WORDS[key] ?? prettify(key);
  const list = [];
  const ids = new Set();
  const add = (group, name, more) => {
    let id = `sounds/${slug(group)}/${slug(name)}`;
    for (let i = 2; ids.has(id); i++) id = `sounds/${slug(group)}/${slug(name)}-${i}`;
    ids.add(id);
    list.push({ id, cat: 'sounds', kind: 'sound', group, name, sub: '', about: '', ...more });
  };

  // ---- the methods of the engine
  const groupOf = (method) => modules.find(([, methods]) => Object.hasOwn(methods, method))?.[0] ?? 'The house';
  const methods = Object.getOwnPropertyNames(Engine.prototype).filter((name) => name.startsWith('play') && !HANDLED.has(name));
  const order = (method) => { const at = modules.findIndex(([, own]) => Object.hasOwn(own, method)); return at < 0 ? 0 : at; };
  for (const method of methods.sort((a, b) => order(a) - order(b))) {
    const base = TITLES[method] ?? soundName(method, words);
    if (method === 'playHeartbeat') { // one heart that goes on beating
      for (const [label, gap, level] of [['calm', 1.15, 0.35], ['afraid', 0.34, 1]]) {
        add(groupOf(method), `${base} (${label})`, { sub: `${method}({ gap: ${gap}, level: ${level} })`, about: about.get(method) ?? '', loop: true, begin: (e) => { e.nextHeart = 0; }, tick: (e) => e.playHeartbeat({ gap, level }) });
      }
      continue;
    }
    for (const [label, args] of VARIANTS[method] ?? [[null, []]]) {
      add(groupOf(method), label ? `${base} (${label})` : base, {
        sub: `${method}(${args.map((value) => JSON.stringify(value)).join(', ')})`, about: about.get(method) ?? '', method,
        play: method === 'playIndoorRain' ? (e) => { e.indoorRain = e.playIndoorRain(...args); } : (e) => e[method](...args),
        end: ENDS[method],
      });
    }
  }

  // ---- footsteps, one for every floor and way of walking
  for (const floor of Object.keys(FLOORS)) {
    for (const [verb, crouching, sprinting] of [['Walking', false, false], ['Running', false, true], ['Sneaking', true, false]]) {
      add('Footsteps', `${verb} on ${floor}`, { sub: `playFootstep(${crouching}, '${floor}', ${sprinting})`, about: about.get('playFootstep') ?? '', play: (e) => e.playFootstep(crouching, floor, sprinting) });
    }
  }

  // ---- the voices that run while somebody is about, and the blow when they have got you
  const monsters = source('monsterSounds');
  for (const kind of voiceKeys(monsters)) {
    add('Voices', kind === 'tries' ? `${resident('seek')}: at a bolted door` : `${resident(kind)}: voice`, {
      sub: `updateVoices, '${kind}'`, about: 'Runs for as long as its monster is about, and swells as it comes closer.', loop: true,
      options: [{ key: 'level', label: 'How close', min: 0, max: 1, value: 1 }, { key: 'strain', label: 'How furious', min: 0, max: 1, value: 0.3 }],
      begin: (e) => { e.voices = null; },
      tick: (e, { level, strain }) => e.updateVoices([{ kind, level, strain }]),
      end: (e) => {
        const at = e.ctx.currentTime;
        e.voices?.forEach((voice) => { voice.out.gain.setTargetAtTime(0, at, 0.05); voice.running.forEach((node) => node.stop(at + 0.3)); });
        e.voices = null;
      },
    });
  }
  for (const kind of scareKeys(monsters)) {
    add('Scares', kind === 'other' ? 'Anybody else: scare' : `${resident(kind)}: scare`, { sub: `playScare('${kind}')`, about: 'The blow when it has got you.', play: (e) => e.playScare(kind) });
  }

  // ---- rooms: the hum, the hiss and the little sounds of each, as you hear them when you stand in it
  const moods = moodKeys(source('soundEngine'));
  const keys = [...new Set([...Object.keys(ROOM_SOUNDS), ...moods, ...Object.keys(special).filter((key) => special[key].hum)])];
  const shared = keys.filter((key) => key !== 'standard' && ROOM_SOUNDS[key] === ROOM_SOUNDS.standard && !moods.includes(key) && !special[key]?.hum);
  for (const key of keys.filter((one) => !shared.includes(one))) {
    add('Room moods', place(key), {
      sub: `setRoomMood('${key}')`, loop: true,
      about: `The hum and the hiss of the place, with its own small sounds now and then.${key === 'standard' && shared.length ? ` The same as: ${shared.map(place).join(', ')}.` : ''}`,
      begin: (e) => { e.setRoomMood(key); e.roomSoundsOf = undefined; },
      tick: (e) => {
        const first = e.roomSoundsOf !== key;
        e.updateRoomSounds(key);
        if (first && e.roomClocks) e.roomClocks = e.roomClocks.map((_, i) => e.ctx.currentTime + 0.4 + i * 1.2); // no long wait for the first of each
      },
      end: quiet,
    });
  }
  const little = new Map([...littleSounds(source('roomSounds'), ROOM_SOUNDS)].map(([play, name]) => [name, play]));
  for (const [name, [play]] of Object.entries(CALL_SOUNDS)) if (!little.has(name)) little.set(name, play);
  for (const [name, play] of [...little].sort(([a], [b]) => a.localeCompare(b))) {
    add('Small sounds of the rooms', prettify(name), { sub: `ROOM_SOUNDS, ${name}`, play: (e) => play(e.ctx, e.masterGain, e.ctx.currentTime + 0.03, 1) });
  }
  for (const name of Object.keys(CALL_SOUNDS)) {
    add('Down the switchboard line', `${prettify(name)} down the line`, { sub: `playCall('${name}')`, seconds: 4.5, begin: (e) => e.openLine(), play: (e) => e.playCall(name), end: (e) => e.closeLine() });
  }

  // ---- music
  const music = (name) => ({ sub: `setMusic('${name}')`, loop: true, begin: (e) => e.setMusic(name), tick: (e) => e.updateMusic(), end: (e) => e.setMusic(null) });
  for (const key of musicKeys(source('hotelSounds'))) add('Music', `Music: ${place(key)}`, { ...music(key), about: 'Slow chords, and now and then a note from a music box.' });
  add('Music', 'The chase theme', {
    ...music('chase'), about: 'Made while you listen: the plain beat plays for the first moments, then the theme.',
    begin: (e) => { e.prepareChaseTheme(0); e.setMusic('chase'); },
    tick: (e) => {
      if (e.themeSamples && !e.themeSource) { e.setMusic(null); e.setMusic('chase'); }
      e.updateMusic();
    },
  });
  add('Music', 'The chase: the plain beat', {
    ...music('chase'), about: 'What the chase plays until the theme is made.',
    begin: (e) => { const made = e.themeSamples; e.themeSamples = null; e.setMusic('chase'); e.themeSamples = made; },
  });

  // ---- the storm outside
  for (const [name, where] of [['Storm: in the courtyard', 'courtyard'], ['Storm: at a hallway window', 'window']]) {
    add('The storm', name, {
      sub: `updateStorm({ place: '${where}' })`, about: 'Rain and wind where you can hear them.', loop: true,
      options: [{ key: 'near', label: 'How near', min: 0, max: 1, value: 1 }, ...(where === 'window' ? [{ key: 'side', label: 'Which side', min: -1, max: 1, value: 0 }] : [])],
      begin: (e) => { e.storm = null; },
      tick: (e, { near, side = 0 }) => e.updateStorm({ place: where, near, side }),
      end: (e) => e.stopStorm(),
    });
  }

  // ---- the two notes of the voice call, when the game has them
  if (voicePanel?.prototype?.chime) {
    add('Voice calls', 'Somebody joins the call', {
      sub: 'VoicePanel.chime()', about: 'Two soft notes.',
      play: (e) => { // the panel brings an audio context of its own; here it plays through the engine's, so that stop and volume work
        const through = { get currentTime() { return e.ctx.currentTime; }, createOscillator: () => e.ctx.createOscillator(), createGain: () => e.ctx.createGain(), destination: e.masterGain, resume: () => null };
        voicePanel.prototype.chime.call({ volume: () => 1, chimedAt: 0, win: { AudioContext: true }, audio: through });
      },
    });
  }
  return list;
}
