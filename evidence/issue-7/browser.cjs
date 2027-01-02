const assert = require('node:assert/strict');
const { createHash } = require('node:crypto');
const { chromium } = require('playwright');

const [url, mode, countryText] = process.argv.slice(2);
assert.equal(new URL(url).hostname, '127.0.0.1');
assert.ok(['watched', 'timeout'].includes(mode));
const country = Number(countryText);
assert.ok([8, 20].includes(country));

const sha = value => createHash('sha256').update(value).digest('hex');
const deskState = ({ unsaved, save, ...desk }) => desk;
const command = (view, action_id, action = 'hold', value = null) =>
  ({ schema: 'goal2/match-command/1', identity: { ...view.identity }, action_id, action, value });

async function run(browser) {
  const context = await browser.newContext({ timezoneId: 'UTC', viewport: { width: 1440, height: 900 } });
  await context.addInitScript(() => {
    localStorage.setItem('goal2', JSON.stringify({ replay: false, muted: true }));
    const OriginalWorker = window.Worker;
    window.receipt = { stops: [], calls: [], frames: 0, substitutions: [], fullBoard: false };
    new MutationObserver(() => {
      const shown = document.querySelector('#page[data-screen=board]');
      if (shown?.textContent.includes('FULL TIME')) window.receipt.fullBoard = true;
    }).observe(document, { subtree: true, childList: true });
    window.Worker = class extends OriginalWorker {
      constructor(...args) {
        super(...args);
        window.matchWorker = this;
        this.names = new Map();
        this.addEventListener('message', ({ data }) => {
          const answer = data.answer, trace = window.receipt;
          const name = this.names.get(data.id);
          this.names.delete(data.id);
          if (!answer) return;
          if (answer.frames) trace.frames += answer.frames.length;
          for (const event of answer.events ?? []) {
            if (event.kind === 'substitution') {
              const { team, off, on } = event.data;
              trace.substitutions.push({ team, off, on, minute: event.minute });
            }
          }
          if (answer.stop) {
            const { context, decision, minute, score } = answer.stop;
            trace.stops.push({ context, decision, minute, score, board: answer.stop.board?.score });
          }
          if (answer.countries && name === 'browse') trace.countries = answer.countries.map(({ name, number }) => [number, name]);
          if (name === 'finish') trace.finish = answer;
          if ('scripted_opponent' in answer) trace.opponent = answer.scripted_opponent;
          if (answer.screens?.some(screen => screen.screen === 'menu')) trace.menu = answer.screens.find(screen => screen.screen === 'menu');
        });
      }
      postMessage(data, transfer) {
        if (data.name === 'play') data.args = { ...data.args, count: 128 };
        if (data.name === 'kick_off' || data.name === 'answer') window.receipt.calls.push({ name: data.name, args: data.args });
        this.names.set(data.id, data.name);
        return super.postMessage(data, transfer);
      }
    };
  });

  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.clock.setFixedTime(new Date('2026-12-25T08:00:00Z'));
  const ready = name => page.locator(`#page[data-screen=${name}]:not([inert])`).waitFor({ timeout: 90000 });
  const button = name => page.getByRole('button', { name, exact: true });
  const key = name => page.keyboard.press(name);
  const ask = (name, args = {}, target = page) =>
    target.evaluate(async ([name, args]) => (await import('./shell.js')).ask(name, args), [name, args]);
  const view = async () => (await ask('match_view')).view;
  const send = (cmd, target = page) => ask('match_command', { command: cmd }, target).then(packet => packet.receipt);
  const proceed = async names => {
    const until = Date.now() + 90000;
    while (Date.now() < until) {
      const current = await page.locator('#page').evaluate(node => node.inert ? null : node.dataset.screen);
      if (names.includes(current)) return;
      if (current === 'bulletin') await key('Enter');
      if (current === 'broken') throw new Error(await page.locator('#page').innerText());
      await page.waitForTimeout(100);
    }
    throw new Error(`Setup did not reach ${names.join(', ')} in the browser`);
  };
  const save = async name => {
    await key('F7');
    await ready('save');
    const field = page.locator('#page[data-screen=save] #name');
    if (await field.count()) {
      while ((await field.innerText()).trim()) await key('Backspace');
    }
    await page.keyboard.type(name);
    await key('Enter');
    await ready('desk');
  };
  const begin = async ({ recovery = false } = {}) => {
    if (recovery) {
      const { rows } = await ask('fixtures');
      for (const row of rows.filter(row => row.watch && !row.own)) {
        await ask('watch', { fixture: row.number });
      }
    }
    await button('play next game').click();
    const until = Date.now() + 180000;
    while (Date.now() < until) {
      const current = await page.evaluate(() => {
        const node = document.querySelector('#page');
        return { screen: node.dataset.screen, inert: node.inert,
          keys: document.querySelector('#keys')?.innerText ?? '' };
      });
      if (!current.inert) {
        if (current.screen === 'menu') {
          const menu = await page.evaluate(() => window.receipt.menu);
          if (menu.asks_watch) await key('y');
          return menu;
        }
        if (current.screen === 'round' || current.screen === 'bulletin') await key('Enter');
        else if (recovery && current.screen === 'pitch') {
          // A later round can place a computer fixture before the owned match.
          if (current.keys.includes('Continue round')) await key('Enter');
          else if (current.keys.includes('R result')) await key('r');
        }
        if (current.screen === 'broken') throw new Error(await page.locator('#page').innerText());
      }
      await page.waitForTimeout(100);
    }
    throw new Error('The round did not reach the human match menu.');
  };
  const resumeCareer = async () => {
    await page.reload();
    await ready('start');
    await key('Enter');
    await ready('desk');
  };
  const start = async () => {
    await page.goto(url);
    await ready('start');
    assert.equal(await page.locator('#page').getAttribute('data-engine'), 'python');
    await key('Enter');
    await ready('managers');
    await key('Tab');
    for (let i = 0; i < 4; i++) await key('Backspace');
    await page.keyboard.type('1990');
    await key('Tab');
    await key('Enter');
    await ready('country');
    const team = await page.evaluate(number => window.receipt.countries.find(row => row[0] === number)[1], country);
    const option = page.locator(`[data-country="${team}"]`);
    for (let i = 0; i < 8 && !await option.count(); i++) await key('ArrowRight');
    await option.click();
    await key('Enter');
    await page.keyboard.type('Evaluator');
    await key('Enter');
    await proceed(['desk']);
    assert.equal((await ask('opponents')).own, country);
  };

  try {
    await start();
    if (mode === 'timeout') {
      const menu = await begin();
      const hold = await page.evaluate(() => window.receipt.opponent);
      assert.deepEqual(hold.edits, []);
      assert.ok(hold.fallbacks.some(item => item.phase === 'pre_match'));
      assert.ok(hold.fallbacks.every(item => item.reason === 'timeout'));
      assert.match(await page.locator('#opponent-readback').innerText(), /timed out, held/);
      const waiting = await view();
      assert.equal(waiting.identity.team, country);
      await key('Enter');
      await ready('choose');
      await key('Enter');
      await ready('pitch');
      await page.waitForFunction(() => Number(document.querySelector('#page')?.dataset.sample) > 16);
      await key('Escape');
      await ready('bench');
      assert.equal((await view()).identity.team, country);
      return { mode, country, timeout: hold.fallbacks, humanCaptain: menu.captain.current, humanBench: true };
    }

    await save('Checkpoint');
    console.error(`Country ${country} selected and saved`);
    const initial = deskState(await ask('desk'));
    const menu = await begin();
    const before = await view();
    const slot = before.identity.slot;
    assert.deepEqual(before.identity.fixture, [9, 1, 8, 20]);
    assert.equal(before.identity.team, country);
    assert.equal(await page.locator('#opponent-readback').innerText(), 'Scripted opponent');

    const readyPair = before.actions.exchange;
    const player = new Map(before.observation.own.players.map(row => [row.player, row]));
    const out = readyPair.outgoing.find(word => player.get(word).position > 0
      && readyPair.incoming.some(next => player.get(next).position === player.get(word).position));
    const on = readyPair.incoming.find(word => player.get(word).position === player.get(out).position);
    assert.ok(out && on);
    await key('Space');
    await ready('squad');
    const rows = (await ask('squad')).squad;
    const chooseRow = async word => {
      const row = page.locator(`#page[data-screen=squad] [data-row="${rows.findIndex(entry => entry?.player === word)}"]`);
      await row.click();
      await key('Enter');
    };
    await chooseRow(out);
    await chooseRow(on);
    await ready('squad');
    await key('Escape');
    await ready('menu');
    let human = await view();
    assert.ok(human.observation.own.eleven.includes(on) && !human.observation.own.eleven.includes(out));

    await key('t');
    await ready('team-tactics');
    await key('Enter');
    await page.waitForFunction(() => document.querySelector('[role=status]')?.textContent.includes('Changed just now'));
    await key('Escape');
    await ready('menu');
    human = await view();
    assert.notEqual(human.observation.own.tactics[4], before.observation.own.tactics[4]);

    const denied = command(human, 'cross-side');
    denied.identity.slot = 1 - slot;
    denied.identity.team = before.identity.fixture[3 - slot];
    assert.equal((await send(denied)).reason, 'wrong_side');
    const captain = menu.captain.available.find(word => word !== menu.captain.current
      && human.observation.own.eleven.includes(word));
    assert.ok(captain);
    const tweak = command(human, 'once', 'set_team_tactic', [1, !human.observation.own.tactics[0]]);
    assert.equal((await send(tweak)).status, 'applied');
    assert.equal((await send(tweak)).reason, 'duplicate');
    await key('Enter');
    await ready('choose');
    assert.match(await page.locator('#page').innerText(), /Choose your captain/);
    await key('Enter');
    await ready('pitch');
    await key('ArrowRight');
    await key('ArrowRight');
    await page.waitForFunction(() => Number(document.querySelector('#page')?.dataset.sample) > 16);
    await key('Escape');
    await ready('bench');
    const paused = await view();
    assert.equal(paused.identity.phase, 'pause');
    const botAttempt = await ask('opponent_policy_command', { command: command(paused, 'bot-answer') });
    assert.equal(botAttempt.receipt.status, 'expired');
    assert.deepEqual(await view(), paused);
    await key('Space');
    console.error(`Country ${country} resumed from the human bench`);

    let full = null;
    const prompt = [];
    async function verifyPrompt(held) {
      const waiting = await view();
      assert.equal(waiting.identity.team, country);
      assert.equal(waiting.identity.phase, held.context);
      const denial = await ask('opponent_policy_command', { command: command(waiting, 'opp-prompt') });
      assert.equal(denial.receipt.status, 'expired');
      assert.deepEqual(await view(), waiting);
      prompt.push({ context: held.context, decision: held.decision, blockedOpponent: true });
    }
    const deadline = Date.now() + 420000;
    let lastProgress = Date.now();
    while (Date.now() < deadline) {
      const { now, held, keys, inert } = await page.evaluate(() => {
        const node = document.querySelector('#page');
        return { now: node.dataset.screen, inert: node.inert, held: window.receipt.stops.at(-1),
          keys: document.querySelector('#keys')?.innerText ?? '' };
      });
      if (inert) {
        await page.waitForTimeout(80);
        continue;
      }
      if (Date.now() - lastProgress > 60000) {
        const sample = await page.locator('#page').getAttribute('data-sample');
        console.error(`Country ${country} on ${now}, last stop ${held?.context} ${held?.minute}, sample ${sample}`);
        lastProgress = Date.now();
      }
      if (now === 'board' && held?.context === 'post_match') {
        full = held;
        await key('Enter');
      } else if (now === 'choose' && held && !prompt.some(row => row.decision === held.decision)) {
        await verifyPrompt(held);
        await key('Enter');
      } else if (['board', 'menu', 'round', 'bulletin'].includes(now)) {
        if (now === 'round' && full) assert.match(await page.locator('#page').innerText(), /your match/);
        await key('Enter');
      } else if (now === 'bench') {
        await key('Space');
      } else if (now === 'pitch') {
        if (keys.includes('Open the bench')) {
          if (!prompt.some(row => row.context === 'substitution_opportunity')) await verifyPrompt(held);
          await key('Enter');
        } else if (keys.includes('Continue')) {
          await key('Enter');
        }
      } else if (now === 'desk') {
        const completed = await page.evaluate(() => {
          const { finish, fullBoard, stops } = window.receipt;
          return { published: Boolean(finish), fullBoard, stopped: stops.findLast(row => row.context === 'post_match') };
        });
        if ((full || completed.fullBoard) && completed.published) {
          full ??= completed.stopped;
          break;
        }
        throw new Error(`The match came back to the desk without publication: ${await page.locator('#page').innerText()}`);
      } else if (now === 'broken') {
        throw new Error(await page.locator('#page').innerText());
      }
      await page.waitForTimeout(80);
    }
    assert.ok(full, 'browser reached the full-time board');
    console.error(`Country ${country} reached full time ${full.score}`);
    await ready('desk');
    const done = await page.evaluate(() => window.receipt);
    const verified = done.finish.scripted_opponent;
    assert.equal(verified.fallbacks.length, 0);
    const tactic = verified.edits.find(row => row.action === 'set_team_tactic');
    assert.equal(tactic.slot, 1 - slot);
    assert.equal(tactic.effective.value, tactic.value[1]);
    const sub = verified.edits.find(row => row.action === 'exchange');
    assert.equal(sub.slot, 1 - slot);
    assert.equal(sub.effective.before - sub.effective.after, 1);
    assert.ok(done.substitutions.some(row => row.team === sub.slot && row.off === sub.value[0] && row.on === sub.value[1]));
    assert.deepEqual(full.score, full.board);
    assert.deepEqual(full.score, verified.score);
    assert.deepEqual(done.finish.screens.find(row => row.screen === 'round' && row.after).match.score, [...full.score].reverse());
    assert.ok(prompt.length > 0, 'at least one human mandatory match prompt');
    const published = deskState(await ask('desk'));
    assert.notDeepEqual(published, initial);

    // Check restart/published save. A second same-origin tab gets its own worker, even with shared saves.
    await save('Checkpoint');
    await resumeCareer();
    assert.deepEqual(deskState(await ask('desk')), published);
    assert.equal((await send(command(paused, 'prior-worker'))).status, 'expired');
    const other = await context.newPage();
    await other.goto(url);
    await other.locator('#page[data-screen=start]').waitFor({ timeout: 90000 });
    assert.equal(await ask('match_view', {}, other).then(packet => packet.view), null);
    await other.keyboard.press('Enter');
    await other.locator('#page[data-screen=desk]').waitFor({ timeout: 90000 });
    assert.deepEqual(deskState(await ask('desk', {}, other)), published);

    console.error(`Country ${country} reopened the published round in both tabs`);
    await begin({ recovery: true });
    const interrupted = await view();
    await assert.rejects(ask('play', { count: null }));
    assert.equal(await view(), null);
    assert.deepEqual(deskState(await ask('desk')), published);
    console.error(`Country ${country} recovered from a failed host request`);
    await resumeCareer();
    await begin({ recovery: true });
    const restarted = await view();
    assert.notEqual(restarted.identity.session, interrupted.identity.session);
    await page.evaluate(() => {
      window.matchWorker.terminate();
      window.matchWorker.dispatchEvent(new ErrorEvent('error', { message: 'Test worker terminated' }));
    });
    await assert.rejects(ask('menu'), /Test worker terminated/);
    await resumeCareer();
    assert.deepEqual(deskState(await ask('desk')), published);
    assert.equal((await send(command(restarted, 'terminated-worker'))).status, 'expired');
    assert.deepEqual(deskState(await ask('desk', {}, other)), published);
    assert.equal(errors.length, 0, JSON.stringify(errors));

    return { mode, country, slot, fixture: before.identity.fixture, humanSetup: {
      exchange: [out, on], tactic: human.observation.own.tactics[4], captain: done.calls.find(row => row.name === 'kick_off').args.captain,
    }, watchedFrames: done.frames, prompts: prompt, bot: verified, botEvents: done.substitutions.filter(row => row.team === 1 - slot),
    final: full, lifecycle: { duplicate: true, wrongSide: true, restart: true, savedRoundReloaded: true,
      independentTab: true, hostFailure: true, workerFailure: true, freshSession: true, heldRoundRolledBack: true } };
  } finally {
    await context.close();
  }
}

(async () => {
  const browser = await chromium.launch({ executablePath: process.env.GOAL2_CHROMIUM || undefined });
  try {
    const build = {};
    for (const file of ['goal2.zip', 'worker.js', 'pyodide/pyodide.mjs']) {
      const reply = await fetch(new URL(file, url));
      assert.ok(reply.ok);
      build[file] = sha(Buffer.from(await reply.arrayBuffer()));
    }
    console.log(JSON.stringify({ chromium: browser.version(), build, trial: await run(browser) }, null, 2));
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
