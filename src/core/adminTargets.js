/**
 * Picks the players out of a command's words: "all", "me", a party member's name, or "@name".
 * Whatever is left over is returned in order, so names can go before or after the other words.
 *
 * @returns {{ players: string[], rest: string[], named: string, unknown: string }}
 *   `named` is what was typed for the players ("" when nobody was named, which means the person typing);
 *   `unknown` is an "@name" that matches nobody.
 */
export function splitPlayers(args, { me, others }) {
  const everyone = [me, ...others];
  const players = new Set();
  const rest = [];
  let named = '';
  for (const word of args) {
    const at = word.startsWith('@');
    const name = (at ? word.slice(1) : word).toLowerCase();
    if (name === 'all' || name === 'everyone') { everyone.forEach((player) => players.add(player)); named = 'all'; continue; }
    // A bare number is always an amount or a room. Write @12 for a player called "12".
    const match = !at && /^[+-]?\d/.test(name) ? undefined
      : name === 'me' ? me : everyone.find((player) => player.toLowerCase() === name);
    if (match) { players.add(match); named ||= word; continue; }
    if (at) return { players: [], rest: [], named: word, unknown: word.slice(1) || '@' };
    rest.push(word);
  }
  return { players: players.size ? [...players] : [me], rest, named, unknown: '' };
}
