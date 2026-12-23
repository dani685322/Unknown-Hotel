// Warmer, softer light from the hotel's own lamps: a touch of candle in the colour and a longer, gentler falloff.
import * as THREE from 'three';

const CANDLE = new THREE.Color(0xffa85c);

/** For a RoomLight that stands for a chandelier or lamp. `warmth` 0 keeps its colour, for the cold places. */
export function softLamp(light, warmth = 0.2) {
  light.color.lerp(CANDLE, warmth);
  light.decay = 1.35;
  return light;
}

/** The longer falloff carries further, so a soft lamp of a big room burns a little less: the room stays about as bright. */
const SOFT_STRENGTH = 0.86;

/**
 * The same for the lamps of the big rooms from Blender. The lamp keeps its plain self, which the 'lowest' preset still shows
 * (see LightPool.softLamps). Only warm light turns warmer: moonlight, gas light and the deep red of a fire keep their colour.
 */
export function softSetLamp(light, warmth = 0.2) {
  const { r, g, b } = light.color;
  const warm = r >= g && g >= b && g > r * 0.55;
  light.soft = { color: light.color.clone().lerp(CANDLE, warm ? warmth : 0), decay: 1.35, strength: SOFT_STRENGTH };
  return light;
}
