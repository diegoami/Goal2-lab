// Run one stock watched policy through either the browser worker or native PyPy.
const assert = require('node:assert/strict');
const { createHash } = require('node:crypto');
const { readFileSync } = require('node:fs');
const { join } = require('node:path');
const { spawn, execFileSync } = require('node:child_process');
const { createInterface } = require('node:readline');
const { parseArgs } = require('node:util');

const order = value => Array.isArray(value) ? value.map(order) : value && typeof value === 'object'
  ? Object.fromEntries(Object.keys(value).sort().map(key => [key, order(value[key])])) : value;
const digest = value => createHash('sha256').update(Buffer.isBuffer(value) ? value : JSON.stringify(order(value))).digest('hex');
const withoutSession = view => ({ ...view, identity: { ...view.identity, session: 'fixture-session' } });
const deskState = ({ unsaved, save, ...desk }) => desk;
const command = (view, action_id, action, value = null) =>
  ({ schema: 'goal2/match-command/1', identity: view.identity, action_id, action, value });

async function run(ask, arm, pace) {
  const trace = [], events = [], frames = createHash('sha256');
  let samples = 0;
  const askView = async () => (await ask('match_view')).view;
  const send = async (position, id, action, value) => (await ask('match_command', { command: command(position, id, action, value) })).receipt;
  const snapshot = (label, view, receipt) => trace.push({ label, phase: view.identity.phase, decision: view.identity.decision,
    revision: view.identity.revision, minute: view.observation.minute, score: view.observation.score, view: digest(withoutSession(view)),
    ...(receipt && { status: receipt.status, reason: receipt.reason, effective: digest(receipt.effective) }) });
  const initial = await ask('desk');
  const menu = (await ask('round')).screens.at(-1);
  assert.equal(menu.screen, 'menu');
  const original = await askView();
  const reset = await ask('reset_source');
  assert.deepEqual(deskState(reset.desk), deskState(initial));
  assert.equal((await send(original, 'old-worker', 'hold')).status, 'expired');
  assert.equal((await ask('round')).screens.at(-1).screen, 'menu');
  const setup = await askView();
  assert.notEqual(setup.identity.session, original.identity.session);
  assert.deepEqual(withoutSession(setup), withoutSession(original));
  snapshot('setup', setup);
  const selected = menu.captain.current;
  const kickoff = await send(setup, 'captain', 'kickoff', selected);
  assert.equal(kickoff.status, 'applied');
  snapshot('kickoff', setup, kickoff);

  function record(packet) {
    for (const packetFrame of packet.frames ?? []) {
      if (samples < 16 || samples % 97 === 0) frames.update(digest(packetFrame));
      samples++;
    }
    for (const event of packet.events ?? []) events.push(event);
  }
  record(await ask('play', { count: 16 }));
  let key = 'bench', intervened = false, finishSeen = false;
  for (let pulls = 0; pulls < 6000; pulls++) {
    const packet = await ask('play', { count: 128, ...(key && { key }) });
    key = null;
    record(packet);
    if (packet.over) { finishSeen = true; break; }
    if (!packet.stop) continue;
    const held = await askView();
    const phase = held.identity.phase;
    if (!intervened && phase === 'pause') {
      const wrong = { ...held, identity: { ...held.identity, slot: 1 - held.identity.slot } };
      const illegal = await send(wrong, 'cross-side', 'hold');
      assert.equal(illegal.reason, 'wrong_side');
      snapshot('cross-side', held, illegal);
      assert.equal((await send(held, 'malformed', 'set_team_tactic', [5, 'toggle'])).status, 'refused');
      assert.deepEqual(await askView(), held);
      if (arm === 'edit') {
        const desired = !held.observation.own.tactics[4];
        const applied = await send(held, 'defence', 'set_team_tactic', [5, desired]);
        assert.equal(applied.status, 'applied');
        assert.equal(applied.effective.value, desired);
        assert.equal((await send(held, 'defence', 'set_team_tactic', [5, desired])).reason, 'duplicate');
        assert.equal((await send(held, 'stale-revision', 'hold')).status, 'expired');
        const fresh = await askView();
        assert.equal(fresh.observation.own.tactics[4], desired);
        snapshot('defence', fresh, applied);
        assert.equal((await send(fresh, 'resume', 'hold')).status, 'applied');
        snapshot('resume', fresh);
      } else {
        const hold = await send(held, 'resume', 'hold');
        assert.equal(hold.status, 'applied');
        snapshot('resume', held, hold);
      }
      assert.equal((await send(held, 'stale-phase', 'hold')).status, 'expired');
      intervened = true;
      if (pace === 'quick') key = 'quick';
    } else {
      const status = await send(held, `hold-${held.identity.decision}`, 'hold');
      assert.equal(status.status, 'applied', phase);
      snapshot('default', held, status);
    }
  }
  assert.ok(intervened && finishSeen, 'trial did not reach its live pause and native completion');
  const result = await ask('finish');
  const finalRound = result.screens.find(screen => screen.screen === 'round' && screen.after);
  assert.ok(finalRound && result.screens.at(-1).screen === 'desk');
  const desk = await ask('desk');
  const reopened = await ask('reload_saved');
  assert.deepEqual(deskState(reopened.desk), deskState(desk));
  const final = trace.findLast(entry => entry.phase === 'post_match');
  assert.ok(final);
  return { fixture: setup.identity.fixture, managedSlot: setup.identity.slot, trace, samples,
    keyFrames: frames.digest('hex'), eventCount: events.length, events: digest(events), playedScore: final.score,
    result: digest(finalRound), publication: digest(result.screens), reload: 'verified' };
}

async function native(options, save) {
  const child = spawn(options.pypy, ['-B', join(__dirname, 'watched_host.py'), '--goal2', options.goal2, '--dat', options.dat, 'serve', save],
    { stdio: ['pipe', 'pipe', 'inherit'] });
  const lines = createInterface({ input: child.stdout })[Symbol.asyncIterator]();
  return { close: () => { child.stdin.end(); child.kill(); }, ask: async (name, args = {}) => {
    child.stdin.write(JSON.stringify([name, args]) + '\n');
    const line = await lines.next();
    assert.ok(!line.done, `PyPy stopped during ${name}`);
    return JSON.parse(line.value);
  } };
}

async function chromium(options, save, fallback) {
  assert.equal(new URL(options.url).hostname, '127.0.0.1');
  const browser = await require('playwright').chromium.launch({ executablePath: process.env.GOAL2_CHROMIUM || undefined });
  const context = await browser.newContext();
  try {
    if (fallback) await context.route('**/goal2_kit.wasm', route => route.fulfill({ status: 404 }));
    const page = await context.newPage();
    const screen = name => page.locator(`#page[data-screen=${name}]`).waitFor({ timeout: 90000 });
    await page.goto(options.url);
    await screen('start');
    assert.equal(await page.locator('#page').getAttribute('data-engine'), fallback ? 'python' : 'rust');
    await page.setInputFiles('#save-file', save);
    await screen('desk');
    return { version: browser.version(), close: () => browser.close(), ask: async (name, args = {}) => {
      if (name === 'load' || name === 'open') return {};
      if (name === 'reset_source') {
        page.once('dialog', dialog => dialog.accept());
        await page.reload();
        await screen('start');
        await page.keyboard.press('Enter');
        await screen('desk');
        return { desk: await page.evaluate(async () => (await import('./shell.js')).ask('desk', {})) };
      }
      return page.evaluate(async ([name, args]) => {
        const { ask } = await import('./shell.js');
        if (name === 'reload_saved') {
          const save = await ask('save', { name: 'Published' });
          await ask('close', {});
          const opened = await ask('open', {}, save.bytes);
          return { opened, desk: await ask('desk', {}) };
        }
        return ask(name, args);
      }, [name, args]);
    } };
  } catch (error) {
    await browser.close();
    throw error;
  }
}

async function trial(options, assignment, arm, backend, repeat) {
  const save = join(options.fixtures, `${assignment}.g2game`);
  const initial = digest(readFileSync(save));
  const tag = { assignment, arm, backend, repeat, pace: options.pace, input: initial };
  let route, timer;
  try {
    const result = await Promise.race([(async () => {
      route = backend === 'pypy' ? await native(options, save) : await chromium(options, save, backend === 'python');
      const ask = async (name, args) => {
        const reply = await route.ask(name, args);
        assert.ok(!reply.error && !reply.failure, `${name}: worker refused or failed`);
        return reply;
      };
      await ask('load');
      await ask('open');
      return run(ask, arm, options.pace);
    })(), new Promise((_, reject) => { timer = setTimeout(() => reject(new Error('trial timeout')), 420000); })]);
    assert.equal(digest(readFileSync(save)), initial);
    return { ...tag, ...(route.version && { chromium: route.version }), status: 'completed', result };
  } catch (error) {
    console.error(`${assignment}/${arm}/${backend}/${repeat}: ${error.stack}`);
    return { ...tag, status: error.message === 'trial timeout' ? 'timeout' : 'failed' };
  } finally {
    clearTimeout(timer);
    if (route) await route.close();
  }
}

async function main() {
  const { values: options } = parseArgs({ options: {
    goal2: { type: 'string' }, dat: { type: 'string' }, pypy: { type: 'string' }, fixtures: { type: 'string' }, url: { type: 'string' },
    assignments: { type: 'string', default: 'A,B' }, arms: { type: 'string', default: 'hold,edit' },
    backends: { type: 'string', default: 'pypy,rust,python' }, repeats: { type: 'string', default: '2' },
    pace: { type: 'string', default: 'watched' }, jobs: { type: 'string', default: '4' },
  } });
  assert.ok(options.goal2 && options.dat && options.pypy && options.fixtures);
  assert.ok(['watched', 'quick'].includes(options.pace));
  assert.ok(/^\d+$/.test(options.repeats) && Number(options.repeats) > 0);
  assert.ok(/^[1-8]$/.test(options.jobs));
  const pin = JSON.parse(readFileSync(join(__dirname, 'watched-fixture.json')));
  const git = (...args) => execFileSync('git', ['-C', options.goal2, ...args], { encoding: 'utf8' }).trim();
  assert.equal(git('rev-parse', 'HEAD'), pin.goal2);
  assert.equal(git('status', '--porcelain', '--untracked-files=no'), '');
  assert.equal(digest(readFileSync(options.dat)), pin.dat);
  for (const [assignment, sha] of Object.entries(pin.saves)) {
    assert.equal(digest(readFileSync(join(options.fixtures, `${assignment}.g2game`))), sha);
  }
  if (options.backends.split(',').some(backend => backend !== 'pypy')) {
    assert.equal(new URL(options.url).hostname, '127.0.0.1');
    for (const [file, sha] of Object.entries(pin.browser)) {
      const reply = await fetch(new URL(file, options.url));
      assert.ok(reply.ok, `build is missing ${file}`);
      assert.equal(digest(Buffer.from(await reply.arrayBuffer())), sha, `unexpected browser file ${file}`);
    }
  }
  const entries = [];
  for (const assignment of options.assignments.split(',')) for (const arm of options.arms.split(',')) {
    assert.ok(['A', 'B'].includes(assignment) && ['hold', 'edit'].includes(arm));
    for (let repeat = 1; repeat <= Number(options.repeats); repeat++) {
      const backends = options.backends.split(',');
      assert.ok(backends.every(backend => ['pypy', 'rust', 'python'].includes(backend)));
      entries.push(...backends.map(backend => [assignment, arm, backend, repeat]));
    }
  }
  const trials = new Array(entries.length), queue = entries.entries();
  await Promise.all(Array.from({ length: Number(options.jobs) }, async () => {
    for (const [index, fields] of queue) {
      trials[index] = await trial(options, ...fields);
      console.error(`${fields.join('/')} ${trials[index].status}`);
    }
  }));
  console.log(JSON.stringify({ schema: 'goal2/watched-parity/1', goal2: pin.goal2, trials }, null, 2));
  if (trials.some(row => row.status !== 'completed')) process.exitCode = 1;
}

if (require.main === module) main().catch(error => { console.error(error); process.exitCode = 1; });
