// Warmer, softer light from the hotel's own lamps: a touch of candle in the colour and a longer, gentler falloff.
import * as THREE from 'three';

const CANDLE = new THREE.Color(0xffa85c);

/** For a RoomLight that stands for a chandelier or lamp. `warmth` 0 keeps its colour, for the cold places. */
export function softLamp(light, warmth = 0.2) {
  light.color.lerp(CANDLE, warmth);
  light.decay = 1.35;
  return light;
}
