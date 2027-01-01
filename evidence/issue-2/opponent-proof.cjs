const assert = require('node:assert/strict');
const { createHash } = require('node:crypto');
const { readFileSync } = require('node:fs');
const { join } = require('node:path');
const { chromium } = require('playwright');

const [holdUrl, treatmentUrl, save, capture, stockUrl] = process.argv.slice(2);
assert.ok(holdUrl && treatmentUrl && save && capture, 'Usage: node opponent-proof.cjs HOLD_URL TREATMENT_URL SAVE CAPTURE_DIR [STOCK_URL]');
for (const url of [holdUrl, treatmentUrl, stockUrl].filter(Boolean)) assert.equal(new URL(url).hostname, '127.0.0.1');
const digest = value => createHash('sha256').update(Buffer.isBuffer(value) ? value : JSON.stringify(value)).digest('hex');
const bySide = (readback, side) => readback.engine.teams.find(team => team.team === side);

async function run(browser, url, treatment) {
  const context = await browser.newContext({ viewport: { width: 1440, height: 1080 } });
  try {
    await context.addInitScript(() => {
      localStorage.setItem('goal2', JSON.stringify({ muted: true, replay: false }));
      const Original = window.Worker;
      window.matchProof = { frames: [], frameCount: 0 };
      window.Worker = class extends Original {
        constructor(...args) {
          super(...args);
          this.addEventListener('message', ({ data }) => {
            const answer = data.answer;
            if (!answer) return;
            const proof = window.matchProof;
            const frames = answer.frames ?? [];
            proof.frameCount += frames.length;
            proof.frames.push(...frames.slice(0, Math.max(0, 16 - proof.frames.length)));
            if (answer.opponent_readback?.context === 'play') proof.kickoff = answer.opponent_readback;
            if (answer.stop) {
              proof.stop = answer.stop;
              proof.later = answer.opponent_readback;
            }
          });
        }
      };
    });
    const page = await context.newPage();
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    const at = name => page.locator(`#page[data-screen=${name}]`).waitFor({ timeout: 90000 });
    const key = value => page.keyboard.press(value);
    const ask = (name, args = {}) => page.evaluate(async ([name, args]) => {
      const { ask } = await import('./shell.js');
      try { return { reply: await ask(name, args) }; }
      catch (error) { return { error: error.message, refusal: Boolean(error.refusal) }; }
    }, [name, args]);
    const read = async () => {
      const { reply } = await ask('menu');
      return { readback: reply.opponent_readback, menu: reply.screens[0] };
    };

    await page.goto(url);
    await at('start');
    assert.equal(await page.locator('#page').getAttribute('data-engine'), 'python');
    await page.setInputFiles('#save-file', save);
    await at('desk');
    for (let i = 0; i < 5; i++) await key('ArrowDown');
    await key('Enter');
    await at('round');
    await key('Enter');
    await at('menu');
    const before = await read();
    if (before.menu.asks_watch) await key('y');
    const id = before.readback.identity;
    assert.deepEqual(id.fixture, [9, 1, 8, 20]);
    assert.deepEqual([id.slot, id.team], [0, 8]);
    assert.equal(bySide(before.readback, 8).defence_system, 'half_pitch');
    const rejected = [];
    for (const [label, attempt, pattern] of [
      ['wrong side', { ...id, slot: 1, team: 20 }, /opponent slot and country/],
      ['stale revision', { ...id, revision: 0 }, /stale or consumed/],
    ]) {
      const refusal = await ask('opponent_trial', { identity: attempt });
      assert.equal(refusal.refusal, true);
      assert.match(refusal.error, pattern);
      assert.deepEqual(await read(), before);
      rejected.push({ label, ...refusal });
    }

    const { reply } = await ask('opponent_trial', { identity: id });
    const receipt = reply.opponent_receipt;
    assert.deepEqual(receipt.before, before.readback.engine);
    assert.deepEqual(receipt.after.teams[1], receipt.before.teams[1]);
    assert.equal(receipt.applications, Number(treatment));
    const expected = treatment ? 'full_pitch' : 'half_pitch';
    assert.equal(receipt.after.teams[0].defence_system, expected);
    const duplicate = await ask('opponent_trial', { identity: id });
    assert.equal(duplicate.refusal, true);
    assert.match(duplicate.error, /already consumed/);
    const accepted = await read();
    assert.deepEqual(accepted.menu, before.menu);
    assert.deepEqual(accepted.readback.engine, receipt.after);

    const output = page.locator('#opponent-readback');
    const shown = `Opponent trial · Eire defence: ${expected.replace('_', ' ')}`;
    assert.equal(await output.innerText(), shown);

    // Take the real human tactics path after the bot's choice, then pick the human captain.
    await key('t');
    await at('team-tactics');
    const human = await ask('team');
    assert.equal(human.reply.tactics.find(row => row.element === 5).word, 'full pitch');
    await key('Enter');
    await page.waitForFunction(() => document.querySelector('[data-tactic="defence system"]')?.getAttribute('aria-label') === 'defence system half pitch');
    await key('Escape');
    await at('menu');
    const humanEdited = await read();
    assert.equal(bySide(humanEdited.readback, 20).defence_system, 'half_pitch');
    assert.equal(bySide(humanEdited.readback, 8).defence_system, expected);
    assert.deepEqual(humanEdited.menu.captain, before.menu.captain);
    await key('Enter');
    await at('choose');
    assert.match(await page.locator('#page').innerText(), /Choose your captain to kick off/);
    await key('Enter');
    await at('pitch');
    await page.waitForFunction(() => Number(document.querySelector('#page[data-screen=pitch]')?.dataset.sample) >= 16);
    const kickoff = await page.evaluate(() => window.matchProof.kickoff);
    assert.equal(bySide(kickoff, 8).defence_system, expected);
    assert.equal(bySide(kickoff, 20).defence_system, 'half_pitch');
    assert.equal(await output.innerText(), shown);
    assert.equal(await output.getAttribute('data-context'), 'play');
    const frames = await page.evaluate(() => window.matchProof.frames);
    assert.equal(frames.length, 16);
    await key('Escape');
    await at('bench');
    const { stop, later, frameCount } = await page.evaluate(() => window.matchProof);
    assert.equal(stop.context, 'pause');
    assert.equal(bySide(later, 8).defence_system, expected);
    assert.equal(bySide(later, 20).defence_system, 'half_pitch');
    assert.equal(await output.innerText(), shown);
    assert.equal(await output.getAttribute('data-context'), 'pause');

    const wrongPause = await ask('answer', { decision: stop.decision, action: 'team', element: 5, country: 8 });
    assert.equal(wrongPause.refusal, true);
    assert.match(wrongPause.error, /Invalid match answer fields/);
    const oldDecision = await ask('answer', { decision: 0, action: 'play' });
    assert.equal(oldDecision.refusal, true);
    assert.match(oldDecision.error, /gone on/);

    await output.screenshot({ path: join(capture, treatment ? 'opponent-treatment.png' : 'opponent-hold.png') });
    await key('Escape');
    await at('menu');
    await key('Enter');
    await at('pitch');
    await page.waitForFunction(count => window.matchProof.frameCount > count, frameCount);
    assert.deepEqual(errors, []);
    return {
      preActionHash: digest({ menu: before.menu, engine: before.readback.engine }),
      fixture: id.fixture,
      engineAcknowledgement: { status: receipt.status, applications: receipt.applications, slot: receipt.command.slot,
        team: receipt.command.team, before: receipt.before.teams[0].tactics, after: receipt.after.teams[0].tactics },
      opponentReadback: { held: bySide(accepted.readback, 8), kickoff: bySide(kickoff, 8), later: bySide(later, 8) },
      human: { unaffectedByEdit: true, screenAndCaptainUnchangedByBot: true, ownDefenceEdited: true, captainSelected: true,
        laterDefence: bySide(later, 20).defence_system, ownershipPreserved: true },
      rejected: [...rejected, { label: 'duplicate', ...duplicate }, { label: 'wrong side at pause', ...wrongPause },
        { label: 'stale pause', ...oldDecision }],
      openingFrameHash: digest(frames), openingFrameCount: frames.length, resumedAfterRefusals: true, browserReadback: shown,
    };
  } finally {
    await context.close();
  }
}

async function stockCheck(browser) {
  const page = await browser.newPage();
  try {
    await page.goto(stockUrl);
    await page.locator('#page[data-screen="start"]').waitFor({ timeout: 90000 });
    assert.equal(await page.locator('#page').getAttribute('data-engine'), 'rust');
    const result = await page.evaluate(async () => {
      const { ask } = await import('./shell.js');
      try { await ask('opponent_trial', { identity: {} }); }
      catch (error) { return { refusal: Boolean(error.refusal), message: error.message }; }
      return null;
    });
    assert.deepEqual(result, { refusal: true, message: 'The opposing trial is unavailable.' });
    assert.equal(await page.locator('#opponent-readback').count(), 0);
    return { backend: 'rust', opponentRequestRefused: true };
  } finally {
    await page.close();
  }
}

(async () => {
  const before = digest(readFileSync(save));
  const browser = await chromium.launch({ executablePath: process.env.GOAL2_CHROMIUM || '/usr/bin/chromium' });
  try {
    const hold = await run(browser, holdUrl, false);
    const treatment = await run(browser, treatmentUrl, true);
    assert.equal(hold.preActionHash, treatment.preActionHash);
    assert.equal(before, digest(readFileSync(save)));
    console.log(JSON.stringify({ result: 'passed', chromium: browser.version(), backend: 'python-in-pyodide',
      saveSha256: before, sourceSaveUnchanged: true, hold, treatment, ...(stockUrl ? { stock: await stockCheck(browser) } : {}) }, null, 2));
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
