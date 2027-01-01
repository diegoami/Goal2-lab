const assert = require('node:assert/strict');
const { createHash } = require('node:crypto');
const { readFileSync } = require('node:fs');
const { chromium } = require('playwright');
const [url, save, ...extras] = process.argv.slice(2);
assert.equal(new URL(url).hostname, '127.0.0.1');
const expected = extras.map(Number);
const hash = value => createHash('sha256').update(value).digest('hex');
const command = (view, action_id, action, value = null) =>
  ({ schema: 'goal2/match-command/1', identity: { ...view.identity }, action_id, action, value });

(async () => {
  const input = hash(readFileSync(save));
  const browser = await chromium.launch({ executablePath: process.env.GOAL2_CHROMIUM || undefined });
  try {
    const page = await browser.newPage();
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    const at = name => page.locator(`#page[data-screen=${name}]`).waitFor({ timeout: 90000 });
    const ask = (name, args = {}) => page.evaluate(async ([name, args]) => (await import('./shell.js')).ask(name, args), [name, args]);
    const view = async () => (await ask('match_view')).view;
    const send = async (position, id, action, value) => (await ask('match_command', { command: command(position, id, action, value) })).receipt;
    const receipt = async (position, id) => (await ask('match_receipt', { session: position.identity.session, action_id: id })).receipt;
    let openingCaptain = null;
    const open = async (checkExtras = true) => {
      let menu = (await ask('round')).screens.at(-1);
      for (let match = 0; menu.screen === 'pitch' && match < 16; match++) {
        assert.equal(menu.managed, null);
        await seek([], 'quick');
        menu = (await ask('finish')).screens.at(-1);
      }
      assert.equal(menu.screen, 'menu');
      const held = await view();
      let captain = menu.captain.current;
      if (checkExtras) {
        assert.ok(expected.every(word => held.observation.own.bench.includes(word)));
        const midfielder = held.observation.own.players.find(row => row.position >= 8 && menu.captain.available.includes(row.player));
        assert.ok(midfielder);
        openingCaptain = captain = midfielder.player;
      }
      await ask('kick_off', { captain });
      return held;
    };
    const seek = async (phases, key) => {
      for (let step = 0; step < 3000; step++) {
        const result = await ask('play', { count: 40, ...(step === 0 && key ? { key } : {}) });
        if (result.over) return null;
        if (!result.stop) continue;
        if (phases.includes(result.stop.context)) return result.stop;
        const { decision, context } = result.stop;
        await ask('answer', { decision, action: { set_piece: 'taker', shootout_order: 'order', substitution_opportunity: 'pass' }[context] ?? 'play',
          ...(context === 'shootout_order' ? { order: [] } : {}) });
      }
      throw new Error(`Missing held phases ${phases}`);
    };
    await page.goto(url);
    await at('start');
    const engine = await page.locator('#page').getAttribute('data-engine');
    assert.equal(engine, 'rust');
    await page.setInputFiles('#save-file', save);
    await at('desk');
    const initial = await ask('desk');
    const opening = await open();
    await seek(['pause'], 'bench');
    const pause = await view();
    assert.equal((await send(pause, 'queue', 'request_substitution', true)).status, 'pending');
    const queued = await view();
    assert.equal(queued.actions.request_substitution.pending, true);
    assert.equal((await send(queued, 'cancel', 'request_substitution', false)).status, 'applied');
    assert.equal((await receipt(pause, 'queue')).status, 'expired');
    const cancelled = await view();
    assert.equal(cancelled.actions.request_substitution.pending, false);
    assert.equal((await send(pause, 'stale-request', 'request_substitution', true)).status, 'expired');
    assert.equal((await send(cancelled, 'request-again', 'request_substitution', true)).status, 'pending');
    assert.equal((await send(await view(), 'resume-pause', 'resume')).status, 'applied');
    const firstOffer = await seek(['substitution_opportunity']);
    assert.ok(firstOffer);
    const offered = await view();
    assert.equal((await receipt(pause, 'request-again')).status, 'applied');
    assert.equal((await send(offered, 'timeout', 'offer', 'timeout')).status, 'applied');
    const nextOffer = await seek(['substitution_opportunity']);
    assert.ok(nextOffer.decision > firstOffer.decision);
    assert.equal((await send(await view(), 'accept', 'offer', 'accept')).status, 'applied');
    const bench = await seek(['substitution']);
    assert.equal(bench.players.length, 20 + expected.length);
    const before = await view();
    const rows = new Map(before.observation.own.players.map(row => [row.player, row]));
    const incoming = expected[0];
    assert.ok(before.actions.exchange.incoming.includes(incoming));
    const lines = new Map(bench.players.filter(Boolean).map(row => [row.player, row.line]));
    const outgoing = openingCaptain;
    assert.ok(before.actions.exchange.outgoing.includes(outgoing) && lines.get(outgoing) !== lines.get(incoming));
    assert.equal((await send(before, 'exchange', 'exchange', [outgoing, incoming])).status, 'applied');
    const after = await view();
    assert.equal(after.rules.substitutions_left, before.rules.substitutions_left - 1);
    assert.ok(after.observation.own.eleven.includes(incoming));
    assert.ok(!after.observation.own.eleven.includes(outgoing));
    assert.equal(after.actions.exchange.incoming.length, before.actions.exchange.incoming.length - 1);
    assert.equal((await send(before, 'exchange', 'exchange', [outgoing, incoming])).reason, 'duplicate');
    assert.equal((await send(after, 're-entry', 'exchange', [incoming, outgoing])).status, 'refused');
    assert.deepEqual(await view(), after);
    const refreshedStop = (await ask('play', { count: 1 })).stop;
    const shape = stop => stop.teams.find(team => team.number === before.identity.team).formation;
    assert.notEqual(shape(bench), shape(refreshedStop));
    await send(await view(), 'resume-bench', 'resume');
    await seek([], 'quick');
    const finish = await ask('finish');
    assert.ok(finish.screens.some(screen => screen.screen === 'desk'));
    const published = await ask('desk');
    assert.notDeepEqual(published.opponent, initial.opponent);
    await page.evaluate(async () => {
      const { ask, store } = await import('./shell.js');
      const { bytes, unsaved, ...record } = await ask('save', { name: 'Verified round' });
      await store('saves', 'put', { ...record, bytes }, record.name);
    });
    await page.reload();
    await at('start');
    await page.keyboard.press('Enter');
    await at('desk');
    const reloaded = await ask('desk');
    assert.deepEqual(reloaded.opponent, published.opponent);
    assert.equal((await send(before, 'prior-worker', 'exchange', [outgoing, incoming])).status, 'expired');
    let competitive = await open(false);
    for (let friendly = 0; competitive.identity.fixture[1] === 1 && friendly < 6; friendly++) {
      await seek([], 'quick');
      const completed = await ask('finish');
      assert.equal(completed.screens.at(-1).screen, 'desk');
      competitive = await open(false);
    }
    assert.notEqual(competitive.identity.fixture[1], 1);
    await seek(['half_time'], 'quick');
    const competitiveExchanges = [];
    for (let change = 0; change < 5; change++) {
      const state = await view();
      assert.equal(state.rules.substitutions_left, 5 - change);
      const positions = new Map(state.observation.own.players.map(row => [row.player, row.position]));
      const domain = state.actions.exchange;
      const out = domain.outgoing.find(word => positions.get(word) && !competitiveExchanges.some(exchange => exchange.incoming === word));
      const on = domain.incoming.find(word => positions.get(word));
      assert.ok(out && on);
      assert.equal((await send(state, `cup-${change}`, 'exchange', [out, on])).status, 'applied');
      const readback = await view();
      assert.equal(readback.rules.substitutions_left, 4 - change);
      assert.ok(readback.observation.own.eleven.includes(on));
      competitiveExchanges.push({ outgoing: out, incoming: on, remaining: readback.rules.substitutions_left });
    }
    const exhausted = await view();
    assert.ok(!exhausted.actions.exchange);
    const eligible = exhausted.observation.own.players.find(row => row.position && row.available && exhausted.observation.own.bench.includes(row.player));
    assert.ok(eligible);
    const sixth = await send(exhausted, 'sixth', 'exchange', [exhausted.observation.own.eleven[1], eligible.player]);
    assert.equal(sixth.reason, 'action_unavailable');
    assert.deepEqual(await view(), exhausted);
    assert.equal((await send(exhausted, 'resume-spent', 'resume')).status, 'applied');
    page.once('dialog', dialog => dialog.accept());
    await page.reload();
    await at('start');
    await page.keyboard.press('Enter');
    await at('desk');
    assert.deepEqual((await ask('desk')).opponent, published.opponent);
    assert.equal((await send(exhausted, 'unpublished-worker', 'resume')).status, 'expired');
    assert.equal(hash(readFileSync(save)), input);
    assert.deepEqual(errors, []);
    console.log(JSON.stringify({ engine, chromium: browser.version(), input, fixture: before.identity.fixture,
      registered: bench.players.length, filled: expected, statuses: ['pending', 'cancelled', 'expired', 'offered', 'timeout', 'accepted', 'applied', 'duplicate', 'refused'],
      offerDecisions: [firstOffer.decision, nextOffer.decision], exchange: { outgoing, incoming, prior: before.rules.substitutions_left,
        remaining: after.rules.substitutions_left, before: before.observation.own.eleven, after: after.observation.own.eleven,
        formation: [shape(bench), shape(refreshedStop)], outgoingWasCaptain: true,
        eligibleBench: [before.actions.exchange.incoming.length, after.actions.exchange.incoming.length],
        outgoingEnergyBar: [opening.observation.own.players.find(row => row.player === outgoing).energy_bar, rows.get(outgoing).energy_bar] },
      competitive: { fixture: competitive.identity.fixture, exchanges: competitiveExchanges, firstExcess: sixth.reason },
      publication: { reloaded: true, staleWorker: 'expired', liveRoundRolledBack: true } }, null, 2));
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
