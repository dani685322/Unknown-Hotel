import assert from 'node:assert/strict';
import test from 'node:test';
import { HOTEL_NIGHT, NIGHT_LAMP, STRIKE, hourWords, hoursGone, hudHour, lampDoor, lampWords, strikeBetween, wakeByLamp } from '../src/core/nightHours.js';
import { floorRecord, placeOf, seedForFloor } from '../src/world/floors.js';
import { layOutHotel } from '../src/world/hotelLayout.js';

const WALK = 6.25;
const DOORS = Array.from({ length: 101 }, (_, door) => door); // Door 0 to the finale at 100
const STRIKES = [0, 9, 17, 25, 34, 42, 50, 59, 67, 75, 84, 92, 100]; // 6 pm, and the first door of every hour after it
const CELLARS = { rooms: 100, lamp: 6 };
const STAIRS = { rooms: 36 };

test('a hundred doors are twelve hours, from 6 pm to 6 am, and an hour is eight or nine doors', () => {
  const hours = [...new Set(DOORS.map((door) => hourWords(door)))];
  assert.deepEqual(hours, ['6 pm', '7 pm', '8 pm', '9 pm', '10 pm', '11 pm', 'midnight', '1 am', '2 am', '3 am', '4 am', '5 am', '6 am']);
  assert.deepEqual(hours.slice(0, -1).map((hour) => DOORS.filter((door) => hourWords(door) === hour).length), [9, 8, 8, 9, 8, 8, 9, 8, 8, 9, 8, 8], 'nine doors at 6 pm, 9 pm, midnight and 3 am, eight at the others');
  assert.deepEqual(DOORS.filter((door) => hourWords(door) === '6 am'), [100], 'the morning is the last door and nothing else');
});

test('the big rooms lie at the hours the plan gives them', () => {
  const { rooms, clockHours } = floorRecord(seedForFloor(1, 1));
  assert.deepEqual({ rooms, clockHours }, HOTEL_NIGHT, 'the table of the floors says the same');
  const big = ['reception', 'courtyard', 'lostproperty', 'dining', 'library', 'seek', 'longhall', 'finale'].map((roomType) => placeOf(roomType, 1));
  assert.deepEqual(big, [0, 17, 25, 37, 50, 71, 85, 100]);
  assert.deepEqual(big.map((door) => hudHour(door)), ['6 pm', '8 pm', '9 pm', '10 pm', 'Midnight', '2 am', '4 am', '6 am']);
  assert.equal(hourWords(placeOf('library', 1)), 'midnight', 'the library is half way through the night');
  assert.equal(hourWords(placeOf('longhall', 1)), '4 am', 'the Concierge goes on his round in the small hours');
});

test('nonsense is never later than the morning or earlier than the evening', () => {
  assert.deepEqual([-3, Number.NaN, undefined, null, 'x', 6.9].map((door) => hourWords(door)), Array(6).fill('6 pm'));
  assert.deepEqual([101, 900, '100'].map((door) => hourWords(door)), ['6 am', '6 am', '6 am']);
});

test('the clock strikes twelve times in a night, on the first door of every hour', () => {
  const heard = DOORS.slice(1).map((door) => strikeBetween(door - 1, door)).filter(Boolean);
  assert.deepEqual(heard.map(({ door }) => door), STRIKES.slice(1));
  assert.deepEqual(heard.map(({ strokes }) => strokes), [7, 8, 9, 10, 11, 12, 1, 2, 3, 4, 5, 6]);
  heard.forEach(({ strokes, gap }) => assert.ok(gap >= 0.45 && strokes * gap <= STRIKE.longest + 1e-9, `${strokes} strokes`));
  assert.equal(heard[5].words, 'The clock strikes midnight.');
});

test('waiting, going back and coming home from the lamp are silent, and a long jump strikes once', () => {
  for (const door of DOORS) assert.equal(strikeBetween(door, door), null);
  for (const [from, to] of [[67, 74], [76, 66], [84, 75], [100, 0]]) assert.equal(strikeBetween(from, to), null, `${from} to ${to}`);
  assert.equal(strikeBetween(3, 75).strokes, 3);
  assert.equal(strikeBetween(3, 75).door, 75);
});

test('the Night Lamp wakes you at the last full hour, at most eight doors back and never further on', () => {
  for (const door of DOORS) {
    const at = lampDoor(door);
    assert.ok(STRIKES.includes(at) && at <= door && door - at <= 8, `Door ${door} leads to ${at}`);
    assert.equal(hourWords(at), hourWords(door), 'you lose doors, never an hour');
    assert.deepEqual(wakeByLamp(door), { room: at, openTo: door, fresh: at === door, moved: at !== door, health: 60, chance: 0.1 });
  }
  assert.deepEqual([67, 60, 45, 42, 34, 84].map((door) => lampDoor(door)), [67, 59, 42, 42, 34, 84]);
});

test('in the Cellars it is every sixth door, on the Back Stairs and in a party you get up where you are', () => {
  assert.deepEqual([5, 6, 22, 46, 59, 100].map((door) => lampDoor(door, CELLARS)), [0, 6, 18, 42, 54, 96]);
  assert.deepEqual([3, 17, 36].map((door) => lampDoor(door, STAIRS)), [3, 17, 36]);
  for (const door of DOORS) assert.equal(wakeByLamp(door, { alone: false }).room, door);
  assert.deepEqual([hourWords(30, CELLARS), hudHour(30, CELLARS), strikeBetween(0, 100, CELLARS), hoursGone(30, CELLARS)], ['', '', null, 0], 'no clock, no hour');
});

test('what is said about it is true', () => {
  assert.equal(lampWords(wakeByLamp(20)), 'The Night Lamp is lit. It is 8 pm again, and the house has noticed.');
  assert.equal(lampWords(wakeByLamp(52)), 'The Night Lamp is lit. It is midnight again, and the house has noticed.');
  assert.equal(lampWords(wakeByLamp(22, { floor: CELLARS }), { floor: CELLARS, name: 'C18' }), 'The Night Lamp is lit. You are back at Door C18, and the house has noticed.');
  for (const woken of [wakeByLamp(17, { alone: false }), wakeByLamp(84)]) assert.equal(lampWords(woken), 'The Night Lamp is lit. You get up where you fell, and the house has noticed.');
});

test('walking back to where you fell takes less than a minute, but falling is never a short cut', () => {
  let longest = 0;
  for (let seed = 1; seed <= 40; seed++) {
    const hotel = layOutHotel(seed);
    for (let door = 1; door < Math.min(HOTEL_NIGHT.rooms, hotel.length); door++) {
      const { room, health, chance } = wakeByLamp(door);
      const seconds = (hotel[room].originZ - hotel[door].originZ) / WALK;
      longest = Math.max(longest, seconds);
      assert.ok(seconds >= 0 && health < 100 && chance > 0, 'you lose ground and health, and the night gets busier');
    }
  }
  assert.ok(longest < 60, `${longest.toFixed(0)} s`);
  assert.equal(NIGHT_LAMP.health, 60);
});
