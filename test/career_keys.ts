/**
 * Goes through the pages of the championship with the keyboard, a pretended gamepad and the mouse. No game behind them: test/ui.html?career=<stages that are over>. Needs the dev server.
 *   node test/career_keys.ts [folder for pictures]
 */
declare const process: { argv: string[]; exit(code: number): never };
export {};
const { RALLIES } = await import('../src/career/season.ts'), all = RALLIES.reduce((n, r) => n + r.stages.length, 0);
const { openBrowser } = await import('../tools/' + 'browser.mjs'), dir = process.argv[2], B = await openBrowser({ w: 1280, h: 720 }); let bad = 0, shot = 0;
const wait = (ms: number) => new Promise(r => setTimeout(r, ms));
try {
  const p = await B.browser.newPage(); await p.setViewport({ width: 1280, height: 720 }); p.on('pageerror', (e: Error) => { bad++; console.log('PAGE ERROR', e.message); });
  /** The menu with a season in which so many stages are over; '' = there is none. */
  const open = async (career: string, more = '') => {
    await p.goto(`http://localhost:5199/test/ui.html?screen=menu&bg=shots/ui/bg/hero_0300.jpg&career=${career}${more}`, { waitUntil: 'domcontentloaded' }); await p.waitForFunction('window.__ready === true', { timeout: 60000 });
    await p.evaluate(() => { const w = window as any; w.__keys = []; addEventListener('keydown', e => w.__keys.push(e.code)); addEventListener('keyup', e => w.__keys.push('-' + e.code)); });
  };
  const state = () => p.evaluate(() => { const w = window as any, top = document.querySelector<HTMLElement>('.page:not(.under)'), s = (q: string) => top?.querySelector(q)?.textContent ?? '', S = w.ui.on.career.season; return { page: document.querySelector<HTMLElement>('.ui')!.dataset.page, item: s('.item.sel span'), note: s('.item.sel small, .item.sel em, .item.sel b') || s('.item.sel'), title: s('h1') || s('h2'), row: s('.row.sel .name'), value: s('.row.sel .value'), much: s('.row.sel .much'), help: s('.help'), sum: s('.sum'), tab: s('.tab.on'), items: [...top?.querySelectorAll('.item') ?? []].map(e => e.textContent).join(' | '), text: top?.textContent ?? '', log: w.__log.at(-1) ?? '', keys: w.__keys.splice(0).join(' '), focus: document.activeElement?.className ?? '', restarts: S?.restarts, stages: S?.results.map((r: unknown[]) => r.length).join(' ') }; });
  const press = async (...keys: string[]) => { for (const k of keys) { await p.keyboard.press(k); await wait(30); } await wait(60); };
  const check = async (what: string, want: Record<string, unknown>) => {
    await wait(40); const s: any = await state(), wrong = Object.entries(want).filter(([k, v]) => v instanceof RegExp ? !v.test(s[k]) : s[k] !== v); if (wrong.length) bad++;
    console.log(wrong.length ? 'WRONG' : 'ok   ', what, wrong.length ? JSON.stringify(wrong.map(([k, v]) => [k, 'is', s[k], 'not', String(v)])) : ''); if (dir) await p.screenshot({ path: `${dir}/career_${String(++shot).padStart(2, '0')}.png` });
  };
  const go = (phase: string) => p.evaluate((f: string) => { const w = window as any; w.go(f); w.ui.update(w.hud); }, phase);

  // the whole menu fits above the key hints, also with a line about something that went wrong
  await open('2', '&all=1'); await p.evaluate(() => { const w = window as any; w.ui.say('The RONIN RS did not arrive. Check the connection.'); });
  for (const [w, h] of [[1280, 720], [1920, 1080], [1024, 600], [1100, 500]]) { await p.setViewport({ width: w, height: h }); await wait(250); const q = await p.evaluate(() => { const b = (s: string) => document.querySelector('.page:not(.under) ' + s)!.getBoundingClientRect(), hints = b('.hints'), all = document.querySelectorAll('.page:not(.under) .item'); return { n: all.length, room: (hints.height ? hints.top : innerHeight) - b('.list').bottom, top: b('header').top }; }); const ok = q.n === 11 && q.room >= 0 && q.top >= 0; if (!ok) bad++; console.log(ok ? 'ok   ' : 'WRONG', `eleven entries in ${w} x ${h}`, ok ? '' : JSON.stringify(q)); if (dir) await p.screenshot({ path: `${dir}/career_menu_${w}.png` }); } await p.setViewport({ width: 1280, height: 720 });

  // a new season
  await open(''); await check('without a season the cursor is on Start stage', { page: 'menu', item: 'Start stage' }); await press('ArrowUp'); await check('Career is the entry above', { item: 'Career', text: /new season/ }); await press('Enter'); await check('it opens the new season', { page: 'newseason', row: 'Car', value: 'VARG R4', keys: '' });
  await press('ArrowRight'); await check('another car', { value: 'RONIN RS' }); await press('ArrowRight', 'ArrowRight', 'ArrowRight', 'ArrowRight'); await check('stops at the last car that is free', { value: 'LUTIN 16' }); await press('ArrowDown', 'ArrowRight'); await check('another level, with what it means', { row: 'Level', value: 'National', help: /won in about/ }); await press('Enter', 'Enter'); await check('Enter goes round', { value: 'Clubman' });
  await press('Escape'); await check('Esc leaves without a season', { page: 'menu', item: 'Career', restarts: undefined }); await press('Enter', 'ArrowUp'); await check('up from the first row is the last one', { row: 'Start season' }); await press('Enter'); await check('the season begins with its first rally', { page: 'rally', title: 'Rally Trollvei', item: 'Start stage', restarts: 3, log: 'career open' });
  await press('Enter'); await check('to the start line; the game does not see the key', { page: 'drive', log: 'career go', keys: '' });

  // pause and time card of a rally
  await go('drive'); await go('pause'); await check('the pause says what a restart is', { page: 'pause', item: 'Continue', text: /3 left/ }); await press('ArrowDown', 'Enter'); await check('a restart is paid for', { page: 'drive', restarts: 2, log: /^career restart/ });
  await go('drive'); await go('pause'); await press('ArrowUp', 'Enter'); await check('leaving costs one too and opens the rally', { page: 'rally', restarts: 1, log: /^career leave/ });
  await press('Enter'); await go('drive'); await go('finish'); await wait(1700); await wait(900); await check('the time card goes on, it does not repeat', { page: 'finish', item: 'Continue' }); const card = await state(); if (/Drive again/.test(card.items)) { bad++; console.log('WRONG the card of a rally offers another run'); } await press('Enter'); await check('and on to the rally', { page: 'rally', log: 'career proceed' });

  // a season that runs: results, championship, giving up
  await open('3'); await check('a season that runs has the cursor', { page: 'menu', item: 'Career', text: new RegExp(`rally 1 of ${RALLIES.length}, SS4`) }); await press('Enter'); await check('its page', { page: 'rally', item: 'Start stage', text: /after 3 of 4 stages/ });
  await press('ArrowDown', 'Enter'); await check('results open on the last stage', { page: 'standings', tab: 'SS3' }); await press('ArrowRight'); await check('no page behind it', { tab: 'SS3' }); await press('ArrowLeft', 'ArrowLeft', 'ArrowLeft'); await check('back to the first stage', { tab: 'SS1' }); await press('Escape'); await check('back, on Results', { page: 'rally', item: 'Results' });
  await press('ArrowDown', 'Enter'); await check('giving up asks first', { page: 'rally', title: 'Give up the season?', item: 'Go on driving' }); await press('Enter'); await check('nothing has happened', { title: 'Rally Trollvei', stages: '3' }); await press('Enter', 'ArrowDown', 'Enter'); await check('given up: the main menu, no season', { page: 'menu', restarts: undefined, text: /new season/ });
  await open('3'); await press('Enter', 'Escape'); await check('Esc goes back to the main menu', { page: 'menu', item: 'Career', log: 'career close', stages: '3' });

  // service
  await open('2', '&hurt=1'); await press('Enter'); await check('the service comes before the stage', { page: 'rally', item: 'Service' }); await press('Enter'); await check('it opens with a suggestion that costs no time', { page: 'service', row: 'Engine', sum: /of 30 min.*none/ });
  await press('ArrowRight', 'ArrowRight', 'ArrowDown', 'ArrowRight', 'ArrowRight', 'ArrowDown', 'ArrowRight', 'ArrowRight', 'ArrowDown', 'ArrowRight', 'ArrowRight', 'ArrowDown', 'ArrowRight', 'ArrowRight'); await check('everything new takes too long', { row: 'Bodywork', value: 'Make new', sum: /Penalty\+\d+0 s$/ });
  await press('Escape'); await check('Esc: nothing is repaired yet', { page: 'rally', item: 'Service' }); await press('Enter', 'ArrowUp'); await check('the last row goes on', { row: 'Drive on', help: /Every minute over 30/ }); await press('Enter'); await check('repaired, now the stage', { page: 'rally', item: 'Start stage', log: /^career serve \d{5}$/, keys: '' });

  // the end of a rally and of the season
  await open('4'); await press('Enter'); await check('the rally is over', { page: 'rally', item: 'Next rally', text: /Final standings/ }); await press('ArrowDown', 'Enter'); await check('results open on the rally', { page: 'standings', tab: 'Rally' }); await press('Enter', 'ArrowDown', 'Enter'); await check('the table', { page: 'standings', title: 'Championship', tab: 'Championship' }); await press('Escape', 'ArrowUp', 'ArrowUp', 'Enter'); await check('on to the next rally', { page: 'rally', title: 'Rally of the Isles', item: 'Start stage', restarts: 3 });
  await open(String(all)); await press('Enter'); await check('the last rally', { item: 'End of the season' }); await press('Enter'); await check('the season is over', { page: 'rally', title: /^(Champion|Finished \d+(st|nd|rd|th))$/, item: 'New season' }); await press('Enter'); await check('and a new one can begin', { page: 'newseason', row: 'Car' }); await press('Escape'); await check('or not', { page: 'menu', restarts: undefined });

  // a gamepad: 0 = A, 1 = B, 12 to 15 = up, down, left, right
  const pad = (i: number) => p.evaluate(async (k: number) => { const set = (k: number) => { const buttons = Array.from({ length: 17 }, (_, j) => ({ pressed: j === k, value: +(j === k) })); navigator.getGamepads = () => [{ buttons, axes: [0, 0, 0, 0] } as any]; }, frames = async (n: number) => { while (n--) await new Promise(r => requestAnimationFrame(r)); }; set(k); await frames(3); set(-1); await frames(3); }, i);
  await open(''); await pad(12); await pad(0); await check('gamepad: a new season', { page: 'newseason', row: 'Car' }); await pad(15); await pad(13); await pad(14); await check('car and level', { row: 'Level', value: 'Clubman' }); await pad(1); await check('B goes back', { page: 'menu', item: 'Career' });
  await open('2', '&hurt=1'); await pad(0); await pad(0); await pad(15); await check('gamepad: service', { page: 'service', row: 'Engine', value: 'Make new' }); await pad(1); await pad(13); await pad(0); await pad(14); await check('results, one page back', { page: 'standings', tab: 'SS1' }); await pad(0); await check('A closes them', { page: 'rally' });

  // the mouse
  const click = async (q: string, n = 0) => { const b = await p.evaluate((s: string, i: number) => { const b = document.querySelectorAll('.page:not(.under) ' + s)[i].getBoundingClientRect(); return { x: b.x + b.width / 2, y: b.y + b.height / 2 }; }, q, n); await p.mouse.move(b.x, b.y); await p.mouse.down(); await p.mouse.up(); await wait(80); };
  await open(''); await click('.item', 0); await click('.more', 1); await check('mouse: the arrow of a row', { page: 'newseason', row: 'Level', value: 'National' }); await click('.row', 2); await check('and the last row', { page: 'rally', log: 'career open' });
  await open('3', '&hurt=1'); await click('.item', 0); await click('.item', 1); await click('.tab', 0); await check('mouse: a tab', { page: 'standings', tab: 'SS1' }); await click('.back'); await check('back', { page: 'rally' });
} finally { await B.close(); }
console.log(bad ? `${bad} WRONG` : 'all fine'); process.exit(bad ? 1 : 0);
