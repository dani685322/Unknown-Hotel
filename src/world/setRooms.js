// The rooms built as one scene in Blender: Seek's hall, the library, the courtyard, the exit, and the big rooms of specialRooms.js.
// Their pieces and floor plans come from blender/seek_hall.py, library.py, courtyard.py and exit_room.py.
import * as THREE from 'three';
import library from '../assets/rooms/library-layout.json';
import courtyard from '../assets/rooms/courtyard-layout.json';
import exit from '../assets/rooms/exit-layout.json';
import seek from '../assets/rooms/seek-layout.json';
import dining from '../assets/rooms/dining-layout.json';
import kitchen from '../assets/rooms/kitchen-layout.json';
import glasshouse from '../assets/rooms/glasshouse-layout.json';
import laundry from '../assets/rooms/laundry-layout.json';
import bedrooms from '../assets/rooms/bedrooms-layout.json';
import bath from '../assets/rooms/bath-layout.json';
import ballroom from '../assets/rooms/ballroom-layout.json';
import theatre from '../assets/rooms/theatre-layout.json';
import lostproperty from '../assets/rooms/lostproperty-layout.json';
import dawn from '../assets/rooms/dawn-layout.json';
import lobby from '../assets/rooms/lobby-layout.json';
import longhall from '../assets/rooms/longhall-layout.json';
import lowerlobby from '../assets/rooms/lowerlobby-layout.json';
import winehall from '../assets/rooms/winehall-layout.json';
import cistern from '../assets/rooms/cistern-layout.json';
import icehouse from '../assets/rooms/icehouse-layout.json';
import cavern from '../assets/rooms/cavern-layout.json';
import workshop from '../assets/rooms/workshop-layout.json';
import lake from '../assets/rooms/lake-layout.json';
import railway from '../assets/rooms/railway-layout.json';
import boilerhouse from '../assets/rooms/boilerhouse-layout.json';
import winder from '../assets/rooms/winder-layout.json';
import { createWater } from '../graphics/water.js';
import { copyPiece, hasSetPieces, placeSetPieces } from '../props/hotelModels.js';
import { createHalo } from '../graphics/Glow.js';
import { RoomLight } from '../graphics/LightPool.js';
import { sparking } from '../graphics/flashes.js';

const SETS = { library: { file: 'library', plan: library }, courtyard: { file: 'courtyard', plan: courtyard }, finale: { file: 'exit', plan: exit }, seek: { file: 'seek', plan: seek },
  lobby: { file: 'lobby', plan: lobby }, // Door 0, with the lift you come in
  dining: { file: 'dining', plan: dining },
  kitchen: { file: 'kitchen', plan: kitchen },
  bath: { file: 'bath', plan: bath },
  ballroom: { file: 'ballroom', plan: ballroom },
  theatre: { file: 'theatre', plan: theatre },
  lostproperty: { file: 'lostproperty', plan: lostproperty },
  // Behind the last door: see dawnMethods.js, which hangs the gate and the shape in the turret itself, because they move.
  dawn: { file: 'dawn', plan: { ...dawn, placements: dawn.placements.filter(({ piece }) => !/^(gate_leaf|shape)/.test(piece)) } },
  longhall: { file: 'longhall', plan: longhall },
  bedrooms: { file: 'bedrooms', plan: bedrooms },
  laundry: { file: 'laundry', plan: laundry },
  glasshouse: { file: 'glasshouse', plan: glasshouse },
  // the Cellars
  lowerlobby: { file: 'lowerlobby', plan: lowerlobby },
  winehall: { file: 'winehall', plan: winehall },
  cistern: { file: 'cistern', plan: cistern },
  icehouse: { file: 'icehouse', plan: icehouse },
  cavern: { file: 'cavern', plan: cavern },
  workshop: { file: 'workshop', plan: workshop },
  lake: { file: 'lake', plan: lake },
  railway: { file: 'railway', plan: railway },
  boilerhouse: { file: 'boilerhouse', plan: boilerhouse },
  winder: { file: 'winder', plan: winder },
};

/** The floor plan of a room type built in Blender, or null for the ordinary rooms. */
export const setPlan = (roomType) => SETS[roomType]?.plan ?? null;

/** Five different places for the code books. Every player in a run gets the same ones from the same `rng`. */
export function chooseBookSpots(rng, { bookSpots } = library, count = 5) {
  const free = [...(bookSpots ?? library.bookSpots)];
  return Array.from({ length: count }, () => free.splice(Math.floor(rng() * free.length), 1)[0]);
}

/** Something in a room that moves by itself. The game calls `userData.tick` with the time in every frame it is in sight. */
function mover(tick) {
  const object = new THREE.Object3D();
  object.userData.tick = tick;
  return object;
}

const RAIN_HEIGHT = 12;
const RAIN_SPEED = 15;

/** Rain over a whole courtyard in one draw: streaks that are stacked twice, so the fall can repeat without a jump. */
function createRain({ width, length }) {
  const drops = Math.round(width * length * 1.1);
  const points = new Float32Array(drops * 12);
  for (let i = 0; i < drops; i++) {
    const x = (Math.random() - 0.5) * width;
    const z = -Math.random() * length;
    const y = Math.random() * RAIN_HEIGHT;
    const streak = 0.28 + Math.random() * 0.3;
    for (const copy of [0, 1]) points.set([x, y + copy * RAIN_HEIGHT, z, x + 0.03, y + copy * RAIN_HEIGHT + streak, z], (i * 2 + copy) * 6);
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(points, 3));
  const rain = new THREE.LineSegments(geometry, new THREE.LineBasicMaterial({ color: 0x8fb0dc, transparent: true, opacity: 0.2, depthWrite: false }));
  rain.frustumCulled = false;
  rain.userData.tick = (time) => { rain.position.y = -((time * RAIN_SPEED) % RAIN_HEIGHT); };
  return rain;
}

/**
 * Fills a room with its pieces and lights its lamps.
 * Returns the lamps for the room's list, everything that moves, and the lift with its gate if there is one.
 */
export function furnishSetRoom(group, roomType, createChandelier) {
  const { file, plan } = SETS[roomType];
  const tickers = [];
  const modelled = hasSetPieces(file);
  if (modelled) group.add(placeSetPieces(file, plan.placements));
  else { // the models did not load: plain blocks where the furniture would stand, so the way through stays the same
    const plain = new THREE.MeshStandardMaterial({ color: 0x1a0d07, roughness: 0.8 });
    plan.colliders.forEach(({ minX, maxX, minZ, maxZ }) => {
      const block = new THREE.Mesh(new THREE.BoxGeometry(maxX - minX, 2.4, maxZ - minZ), plain);
      block.position.set((minX + maxX) / 2, 1.2, (minZ + maxZ) / 2);
      group.add(block);
    });
  }
  plan.moving?.forEach(({ piece, x, y = 0, z, rotY = 0, node, axis, speed, swing }) => {
    const machine = copyPiece(`${file}:${piece}`);
    if (!machine) return;
    machine.position.set(x, y, z);
    machine.rotation.y = rotY;
    group.add(machine);
    const wheel = machine.getObjectByName(node);
    if (wheel) tickers.push(mover((time) => { wheel.rotation[axis] = swing ? Math.sin(time * speed + x) * swing : (time * speed) % (Math.PI * 2); }));
  });
  if (roomType === 'courtyard') {
    const rain = createRain(plan.size);
    group.add(rain);
    tickers.push(rain);
  }

  plan.water?.forEach((pool) => { const water = createWater(pool); group.add(water); tickers.push(water); });

  let lift = null;
  const car = plan.lift && copyPiece(`${file}:lift`);
  if (car) {
    car.position.set(plan.lift.x, plan.lift.y ?? 0, plan.lift.z);
    car.rotation.y = plan.lift.rotY ?? 0;
    group.add(car);
    const gate = car.getObjectByName('gate');
    if (gate) {
      gate.userData.slide = 2.1; // metres to the side, instead of swinging like a door
      lift = { frame: car, pivot: gate };
    }
  }

  const lamps = plan.lights.map(({ x, y, z, color, intensity, distance, spark }, index) => {
    const tint = new THREE.Color(color).getHex();
    const light = new RoomLight(tint, intensity, distance, 1.7);
    light.position.set(x, y, z);
    const halo = createHalo(tint, y > 5 ? 4 : 1.8, 0.45);
    halo.position.set(x, y, z);
    const lamp = new THREE.Group();
    lamp.position.set(x, y, z);
    group.add(light, halo, lamp);
    const entry = { light, baseIntensity: intensity, group: lamp, halo };
    if (spark) {
      const { baseOpacity } = halo.userData;
      tickers.push(mover((time) => {
        const power = sparking(time, index);
        entry.baseIntensity = intensity * power;
        halo.userData.baseOpacity = baseOpacity * Math.min(1, power);
      }));
    }
    return entry;
  });
  // Hung by the game, because Seek can tear them down.
  plan.chandeliers?.forEach(({ x, y, z }) => {
    const chandelier = createChandelier(true);
    chandelier.position.set(x, y, z);
    const light = new RoomLight(0xff2e3b, 1.2, 13, 1.7);
    light.position.set(x, y - 1, z);
    const halo = createHalo(0xff4a55, 2.2, 0.45);
    halo.position.set(x, y - 0.9, z);
    group.add(chandelier, light, halo);
    lamps.push({ light, baseIntensity: light.intensity, group: chandelier, halo, hangsAt: { x, y } });
  });
  return { lamps, tickers, lift };
}
