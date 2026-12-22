// What belongs into which tab of the chat, and how long it stays on screen. The window itself is in ui/ChatWindow.js.

export const CHAT = {
  keeps: 80, // messages
  length: 80, // letters in one message
  popsUp: 8, // seconds a new message stays while the window is closed
  bubble: 6, // seconds over the head of whoever said it
};
export const EVERYTHING = '*all';
export const PARTY = '*party';

/** The tabs: everything, what the party says, and one for every teammate to whisper to. Alone there is nothing to choose. */
export function chatTabs(mates) {
  if (!mates.length) return [{ id: EVERYTHING, name: 'All' }];
  return [{ id: EVERYTHING, name: 'All' }, { id: PARTY, name: 'Party' }, ...mates.map((name) => ({ id: name, name }))];
}

/** Whether a message is shown in a tab. `whom`: null for the hotel's own notices, '' for the party, a name for a whisper with them. */
export function belongsTo({ whom }, tab) {
  if (tab === EVERYTHING) return true;
  if (tab === PARTY) return whom === '';
  return whom === tab;
}

/** Who hears what you type in a tab: '' is the whole party. */
export const heardBy = (tab) => (tab === EVERYTHING || tab === PARTY ? '' : tab);

/** Breaks a message into at most `most` lines for the bubble over a head. A word that is too long is cut. */
export function bubbleLines(text, width = 22, most = 3) {
  const lines = [''];
  for (const word of String(text ?? '').trim().split(/\s+/)) {
    let rest = word;
    while (rest) {
      const line = lines[lines.length - 1];
      if (!line && rest.length > width) { lines[lines.length - 1] = rest.slice(0, width); rest = rest.slice(width); lines.push(''); continue; }
      if (line && line.length + 1 + rest.length > width) { lines.push(''); continue; }
      lines[lines.length - 1] = line ? `${line} ${rest}` : rest;
      rest = '';
    }
  }
  const full = lines.filter(Boolean);
  if (full.length <= most) return full;
  return [...full.slice(0, most - 1), `${full[most - 1].slice(0, width - 1)}…`];
}
