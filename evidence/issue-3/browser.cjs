const assert = require('node:assert/strict');
const { createHash } = require('node:crypto');
const { readFileSync } = require('node:fs');
const { chromium } = require('playwright');

const [proof, stock, save] = process.argv.slice(2);
for (const url of [proof, stock]) assert.equal(new URL(url).hostname, '127.0.0.1');
const command = (view, action_id, action = 'hold', value = null) =>
  ({ schema: 'goal2/match-command/1', identity: { ...view.identity }, action_id, action, value });
const safe = view => ({ ...view, identity: { ...view.identity, session: 'browser-session' } });
const dataHash = bytes => createHash('sha256').update(bytes).digest('hex');

async function run(browser, url, treatment) {
  const context = await browser.newContext({ viewport: { width: 1440, height: 1080 } });
  try {
    await context.addInitScript(() => localStorage.setItem('goal2', JSON.stringify({ muted: true, replay: false })));
    const page = await context.newPage();
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    const at = name => page.locator(`#page[data-screen=${name}]`).waitFor({ timeout: 90000 });
    const key = value => page.keyboard.press(value);
    const ask = (name, args = {}) => page.evaluate(async ([name, args]) => {
      const { ask } = await import('./shell.js');
      return ask(name, args);
    }, [name, args]);
    const arrive = async (reopen = false) => {
      await at('start');
      if (reopen) await key('Enter');
      else await page.setInputFiles('#save-file', save);
      await at('desk');
      for (let i = 0; i < 5; i++) await key('ArrowDown');
      await key('Enter');
      await at('round');
      await key('Enter');
      await at('menu');
      if ((await ask('menu')).screens[0].asks_watch) await key('y');
    };
    await page.goto(url);
    await arrive();
    const browserEngine = await page.locator('#page').getAttribute('data-engine');
    assert.equal(browserEngine, treatment ? 'python' : 'rust');
    const human = (await ask('match_view')).view;
    assert.deepEqual(human.identity.fixture, [9, 1, 8, 20]);
    assert.deepEqual([human.identity.slot, human.identity.team], [1, 20]);
    assert.deepEqual(Object.keys(human.observation.opponent).sort(), ['eleven', 'team']);
    assert.equal(human.actions.hold.default, 'captain_default');
    const desired = !human.observation.own.tactics[4];
    const edit = command(human, 'human-setting', 'set_team_tactic', [5, desired]);
    const blocked = await ask('match_command', { command: { ...edit, identity: { ...edit.identity, slot: 0, team: 8 } } });
    assert.equal(blocked.receipt.reason, 'wrong_side');
    assert.deepEqual((await ask('match_view')).view, human);
    const policy = await ask('opponent_policy_view');
    assert.equal('opponent_readback' in policy, false);
    let bot = null;
    if (treatment) {
      assert.deepEqual([policy.view.identity.slot, policy.view.identity.team], [0, 8]);
      assert.deepEqual(Object.keys(policy.view.observation.opponent).sort(), ['eleven', 'team']);
      const intent = command(policy.view, 'bot-setting', 'set_team_tactic', [5, true]);
      const opposed = await ask('opponent_policy_command', { command: { ...intent, identity: { ...intent.identity, slot: 1, team: 20 } } });
      assert.equal(opposed.receipt.reason, 'wrong_side');
      const applied = await ask('opponent_policy_command', { command: intent });
      assert.equal('opponent_readback' in applied, false);
      assert.equal(applied.receipt.status, 'applied');
      assert.equal(applied.receipt.effective.defence_system, 'full_pitch');
      assert.equal((await ask('opponent_policy_command', { command: intent })).receipt.reason, 'duplicate');
      assert.deepEqual((await ask('match_view')).view, human);
      bot = { view: safe(policy.view), receipt: applied.receipt };
    } else {
      assert.equal(policy.view, null);
      assert.equal((await ask('opponent_policy_command', { command: edit })).receipt.status, 'expired');
    }
    const applied = (await ask('match_command', { command: edit })).receipt;
    assert.equal(applied.status, 'applied');
    assert.equal(applied.effective.value, desired);
    assert.equal((await ask('match_command', { command: edit })).receipt.reason, 'duplicate');
    assert.equal((await ask('match_command', { command: { ...edit, action_id: 'stale-edit' } })).receipt.status, 'expired');
    const renewed = (await ask('match_view')).view;
    assert.equal(renewed.observation.own.tactics[4], desired);
    await key('Enter');
    await at('choose');
    await key('Enter');
    await at('pitch');
    await page.waitForFunction(() => Number(document.querySelector('#page[data-screen=pitch]')?.dataset.sample) >= 16);
    assert.equal((await ask('match_view')).view, null);
    assert.equal((await ask('match_command', { command: command(renewed, 'old-phase') })).receipt.status, 'expired');
    await key('Escape');
    await at('bench');
    const pause = (await ask('match_view')).view;
    assert.equal(pause.identity.phase, 'pause');
    assert.equal(pause.observation.own.tactics[4], desired);
    const [marker] = Object.keys(pause.actions.set_marking.targets);
    const staleTarget = (await ask('match_command', { command: command(pause, 'stale-target', 'set_marking', [Number(marker), 65535]) })).receipt;
    assert.equal(staleTarget.status, 'refused');
    assert.deepEqual((await ask('match_view')).view, pause);
    await key('Escape');
    await at('menu');
    await key('Enter');
    await at('pitch');
    page.once('dialog', dialog => dialog.accept());
    await page.reload();
    await arrive(true);
    const refresh = (await ask('match_view')).view;
    assert.notEqual(refresh.identity.session, renewed.identity.session);
    assert.equal((await ask('match_command', { command: command(renewed, 'old-session') })).receipt.status, 'expired');
    assert.equal(refresh.observation.own.tactics[4], human.observation.own.tactics[4]);
    assert.deepEqual(errors, []);
    return { browserEngine, bot, human: safe(human), applied, pause: safe(pause), rejected: [blocked.receipt, staleTarget], refresh: 'expired' };
  } finally {
    await context.close();
  }
}

(async () => {
  const before = dataHash(readFileSync(save));
  const browser = await chromium.launch({ executablePath: process.env.GOAL2_CHROMIUM || undefined });
  try {
    const results = [];
    for (const [url, treatment] of [[proof, true], [stock, false]]) results.push(await run(browser, url, treatment));
    assert.equal(dataHash(readFileSync(save)), before);
    console.log(JSON.stringify({ browser: browser.version(), input: before, results }, null, 2));
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
