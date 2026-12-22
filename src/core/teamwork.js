// Falling and being helped up in a party, and the gestures. Pure rules, so that they can be tested.

/** How long you lie on the floor before it is over: less each time in one run. */
export const downSeconds = (timesFallen) => [28, 20, 14, 10][Math.min(3, Math.max(0, timesFallen - 1))];
export const HELP_SECONDS = 2.6;
export const HELP_REACH = 2.5;
export const HEALTH_AFTER_HELP = 40;
/** After getting up nothing can hurt you for a moment. */
export const MERCY_SECONDS = 2.5;

/** Whether falling means lying there and waiting: only while somebody of the party is still on their feet near by. */
export const canWaitForHelp = ({ inParty, room }, teammates) => inParty && teammates.some((mate) => !mate.bot && mate.hp > 0 && Math.abs(mate.room - room) <= 1);

/** One step of lying there. Returns 'waiting', or 'over' when nobody can come in time. */
export function stepDown(down, dt, someoneStands) {
  down.left -= dt;
  if (!someoneStands) down.alone = (down.alone ?? 0) + dt;
  else down.alone = 0;
  return down.left <= 0 || down.alone > 1.5 ? 'over' : 'waiting';
}

/** One step of helping: you have to stay close and keep still. Returns 'helping', 'done' or 'stopped'. */
export function stepHelp(help, dt, { distance, moving, stillDown }) {
  if (!stillDown || distance > HELP_REACH + 0.4 || moving) return 'stopped';
  help.time += dt;
  return help.time >= HELP_SECONDS ? 'done' : 'helping';
}

/** The gestures, in the order of their number keys. `clip` is the movement of the teammate's figure. */
export const GESTURES = [
  { clip: 'wave', name: 'Wave' },
  { clip: 'beckon', name: 'Come here' },
  { clip: 'point', name: 'Over there' },
  { clip: 'shush', name: 'Quiet!' },
  { clip: 'cheer', name: 'Hooray' },
  { clip: 'dance', name: 'Dance' },
];
/** Reads "/e dance" and "/dance" from the chat. Returns the clip, or null when it is no gesture. */
export function gestureFromChat(text) {
  const word = /^\s*\/(?:e(?:mote)?\s+)?([a-z]+)\s*$/i.exec(String(text ?? ''))?.[1]?.toLowerCase();
  return GESTURES.find(({ clip }) => clip === word)?.clip ?? null;
}
