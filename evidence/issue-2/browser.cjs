const assert = require('node:assert/strict');
const { createHash } = require('node:crypto');
const { join } = require('node:path');
const { chromium } = require('playwright');

const [url, save, capture] = process.argv.slice(2);
assert.ok(url && save && capture, 'Usage: node browser.cjs LOOPBACK_URL TEST_SAVE CAPTURE_DIR');
assert.equal(new URL(url).hostname, '127.0.0.1', 'Keep the private fixture on loopback.');

const tacticSelector = '[data-tactic="defence system"]';
const digest = value => createHash('sha256').update(JSON.stringify(value)).digest('hex');

async function run(browser, arm) {
  const context = await browser.newContext({ viewport: { width: 1440, height: 1080 } });
  try {
    // Observe the stock worker's messages without changing or answering them.
    await context.addInitScript(() => {
      const WorkerClass = window.Worker;
      window.matchProof = { frames: [], stops: [], played: 0 };
      window.Worker = class extends WorkerClass {
        constructor(...args) {
          super(...args);
          this.addEventListener('message', ({ data }) => {
            const frames = data.answer?.frames ?? [];
            const proof = window.matchProof;
            proof.played += frames.length;
            proof.frames.push(...frames.slice(0, Math.max(0, 16 - proof.frames.length)));
            if (data.answer?.stop) proof.stops.push(data.answer.stop);
          });
        }
      };
    });
    const page = await context.newPage();
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    const at = async name => page.locator(`#page[data-screen=${name}]`).waitFor({ timeout: 90000 });
    const key = name => page.keyboard.press(name);
    const ask = (name, args = {}) => page.evaluate(async ([name, args]) => {
      const { ask } = await import('./shell.js');
      try { return { reply: await ask(name, args) }; }
      catch (error) { return { error: error.message, refusal: Boolean(error.refusal) }; }
    }, [name, args]);
    const read = async () => {
      const { reply } = await ask('team');
      const tactic = reply.tactics.find(row => row.name === 'defence system');
      assert.equal(tactic.element, 5);
      assert.equal(await page.locator(tacticSelector).getAttribute('aria-label'), `defence system ${tactic.word}`);
      return { country: reply.country, word: tactic.word };
    };
    const readStop = () => page.evaluate(() => {
      const stop = window.matchProof.stops.at(-1);
      return { decision: stop.decision, context: stop.context, country: stop.team.country,
        defence: stop.team.tactics.find(tactic => tactic.element === 5).word };
    });

    await page.goto(url);
    await at('start');
    assert.equal(await page.locator('#page').getAttribute('data-engine'), 'rust');
    let setupRefusal = null;
    if (arm === 'hold') {
      await key('Enter');
      await at('managers');
      await key('ArrowRight');
      await key('Enter');
      setupRefusal = (await page.locator('[role=status]').innerText()).trim();
      assert.equal(setupRefusal, '2 to 6 managers come later: choose 1.');
      await key('Escape');
      await at('start');
    }
    await page.setInputFiles('#save-file', save);
    await at('desk');
    for (let i = 0; i < 5; i++) await key('ArrowDown');
    await key('Enter');
    await at('round');
    await key('Enter');
    await at('menu');
    const { reply } = await ask('menu');
    const match = reply.screens[0];
    if (match.asks_watch) await key('y');
    const human = match.teams.find(team => team.country === match.side);
    const opponent = match.teams.find(team => team.country !== match.side);
    assert.ok(human.number && opponent.number && human.number !== opponent.number);
    await key('t');
    await at('team-tactics');
    const before = await read();
    assert.equal(before.country, human.country);
    const beforeHash = digest({ match, before });

    let rejected = null;
    if (arm === 'opponent-attempt') {
      rejected = await ask('team_tactic', { element: 5, country: opponent.number });
      assert.match(rejected.error, /unexpected keyword argument 'country'/);
      await page.locator(tacticSelector).screenshot({ path: join(capture, 'browser-opponent-attempt.png') });
    }
    if (arm === 'human-control') {
      await key('Enter');
      await page.waitForFunction(() => document.querySelector('[role=status]')?.textContent.includes('Changed just now'));
      await page.locator(tacticSelector).screenshot({ path: join(capture, 'browser-human-control.png') });
    }
    const after = await read();
    const renderedNote = (await page.locator('[role=status]').innerText()).trim();
    if (arm === 'human-control') assert.notEqual(after.word, before.word);
    else assert.deepEqual(after, before);

    await key('Escape');
    await at('menu');
    await key('Enter');
    await at('choose');
    assert.match(await page.locator('#page').innerText(), /Choose your captain to kick off/);
    await key('Enter');
    await at('pitch');
    await page.waitForFunction(() => Number(document.querySelector('#page[data-screen=pitch]')?.dataset.sample) >= 16);
    const openingFrames = await page.evaluate(() => window.matchProof.frames);
    assert.equal(openingFrames.length, 16);
    assert.match(await page.locator('#page').innerText(), new RegExp(`YOUR SIDE: ${human.country}`, 'i'));
    await key('Escape');
    await at('bench');
    const stopped = await readStop();
    assert.equal(stopped.context, 'pause');
    assert.equal(stopped.country, human.country);
    assert.equal(stopped.defence, after.word);
    const stale = await ask('answer', { decision: 0, action: 'team', element: 5 });
    assert.deepEqual(stale, { error: 'The match has gone on since.', refusal: true });
    if (arm === 'paused-opponent-attempt') {
      const wrongSide = await ask('answer', { decision: stopped.decision, action: 'team', element: 5, country: opponent.number });
      assert.match(wrongSide.error, /unexpected keyword argument 'country'/);
      const afterFailure = await ask('answer', { decision: stopped.decision, action: 'play' });
      assert.deepEqual(afterFailure, { error: 'No round is being played.', refusal: true });
      const desk = await ask('desk');
      assert.equal(desk.reply.team.name, human.country);
      assert.equal(desk.reply.unsaved, false);
      return { arm, beforeHash, openingFrameHash: digest(openingFrames), stopped, stale,
        wrongSide, afterFailure, publishedCareerAvailable: true };
    }
    await key('Escape');
    await at('menu');
    await key('t');
    await at('team-tactics');
    assert.equal(await page.locator(tacticSelector).getAttribute('aria-label'), `defence system ${after.word}`);
    await key('Escape');
    await at('menu');
    const frameCountAtPause = await page.evaluate(() => window.matchProof.played);
    await key('Enter');
    await at('pitch');
    await page.waitForFunction(count => window.matchProof.played > count, frameCountAtPause);
    assert.deepEqual(errors, []);
    return { arm, teams: [human.country, opponent.country], before, beforeHash, rejected, after,
      setupRefusal, renderedNote, openingFrameHash: digest(openingFrames), openingFrames: openingFrames.length,
      stopped, stale, humanCaptainPrompt: true, resumedAfterRefusals: true, pageErrors: errors };
  } finally {
    await context.close();
  }
}

(async () => {
  const browser = await chromium.launch({ executablePath: process.env.GOAL2_CHROMIUM || '/usr/bin/chromium' });
  try {
    const hold = await run(browser, 'hold');
    console.error('Hold reached the pitch and resumed after a stale answer.');
    const attempt = await run(browser, 'opponent-attempt');
    console.error('The held opponent attempt was refused and the match resumed.');
    const human = await run(browser, 'human-control');
    console.error('The human edit persisted through kickoff and a later pause.');
    const pausedAttempt = await run(browser, 'paused-opponent-attempt');
    console.error('The malformed paused answer discarded the held round.');
    assert.equal(hold.beforeHash, attempt.beforeHash);
    assert.equal(hold.beforeHash, human.beforeHash);
    assert.equal(hold.beforeHash, pausedAttempt.beforeHash);
    assert.equal(hold.openingFrameHash, attempt.openingFrameHash);
    assert.equal(hold.openingFrameHash, pausedAttempt.openingFrameHash);
    console.log(JSON.stringify({ result: 'blocked', chromium: browser.version(), engine: 'rust',
      hold, attempt, human, pausedAttempt }, null, 2));
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
