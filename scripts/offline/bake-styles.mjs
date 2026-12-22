// Lets the page's own Tailwind script make every style the game can ask for, and saves them.
// Run it again after new Tailwind classes were used in the page (needs Chrome and internet):
// node scripts/offline/bake-styles.mjs . scripts/offline/styles.css
import fs from 'node:fs';
import path from 'node:path';
import { openChrome } from './chrome.mjs';

const [root, out] = process.argv.slice(2);
const words = new Set();
const read = (file) => { for (const word of fs.readFileSync(file, 'utf8').split(/[\s"'`<>=;{}()$,]+/)) if (/^!?-?[a-z][\w:./%#[\]!-]*$/.test(word) && word.length < 60) words.add(word); };
read(path.join(root, 'index.html'));
for (const file of fs.readdirSync(path.join(root, 'src'), { recursive: true })) if (file.endsWith('.js')) read(path.join(root, 'src', file));

const chrome = await openChrome();
try {
  // The page itself, so that its own Tailwind settings (if any) count, but without the game.
  const html = fs.readFileSync(path.join(root, 'index.html'), 'utf8').replace(/<script type="module"[^>]*><\/script>/, '').replace(/<link[^>]*>/g, '');
  const { frameTree } = await chrome.send('Page.getFrameTree');
  await chrome.send('Page.setDocumentContent', { frameId: frameTree.frame.id, html });
  const result = await chrome.run(`
    const sheets = () => [...document.querySelectorAll('style')].filter((style) => style.textContent.includes('--tw-'));
    for (let i = 0; i < 80 && !sheets().length; i++) await new Promise((done) => setTimeout(done, 250));
    if (!sheets().length) throw new Error('Tailwind did not answer');
    const before = sheets()[0].textContent.length;
    const extra = document.createElement('i'); extra.setAttribute('class', ${JSON.stringify([...words].join(' '))}); extra.style.display = 'none'; document.body.append(extra);
    let last = 0; let still = 0;
    for (let i = 0; i < 80 && still < 6; i++) { await new Promise((done) => setTimeout(done, 250)); const now = sheets()[0].textContent.length; still = now === last && now !== before ? still + 1 : 0; last = now; }
    return { count: sheets().length, before, css: sheets()[0].textContent, place: [...document.head.children].map((part) => part.tagName + '#' + part.id) };`);
  fs.writeFileSync(out, result.css);
  console.log(`${words.size} words tried, ${result.count} sheet, ${result.before} characters for the page alone, ${result.css.length} for the whole game`);
  console.log(result.place.join(' '));
} finally { await chrome.close(); }
