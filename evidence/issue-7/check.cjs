const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');

const [path = 'evidence/issue-7/browser.json'] = process.argv.slice(2);
const { watched, timeout } = JSON.parse(readFileSync(path));
assert.deepEqual(watched.map(row => row.trial.slot).sort(), [0, 1]);
assert.deepEqual(watched[0].build, watched[1].build);
assert.deepEqual(watched[0].build['goal2.zip'], timeout.build['goal2.zip']);
assert.notEqual(watched[0].build['worker.js'], timeout.build['worker.js']);
for (const { trial } of watched) {
  const { slot, country, humanSetup, prompts, bot, botEvents, final, lifecycle } = trial;
  assert.equal(country, trial.fixture[2 + slot]);
  assert.deepEqual(trial.fixture, [9, 1, 8, 20]);
  assert.ok(trial.watchedFrames > 16 && humanSetup.captain && humanSetup.exchange.length === 2);
  assert.ok(prompts.length && prompts.every(row => row.blockedOpponent));
  assert.deepEqual(bot.fallbacks, []);
  const [tactic, exchange] = bot.edits;
  assert.equal(bot.edits.length, 2);
  assert.equal(tactic.action, 'set_team_tactic');
  assert.equal(tactic.slot, 1 - slot);
  assert.equal(tactic.effective.value, tactic.value[1]);
  assert.equal(exchange.action, 'exchange');
  assert.equal(exchange.slot, 1 - slot);
  assert.equal(exchange.effective.before - exchange.effective.after, 1);
  assert.ok(exchange.effective.eleven.includes(exchange.value[1]));
  assert.ok(botEvents.some(row => row.off === exchange.value[0] && row.on === exchange.value[1]));
  assert.deepEqual(final.score, final.board);
  assert.deepEqual(final.score, bot.score);
  for (const key of ['duplicate', 'wrongSide', 'restart', 'savedRoundReloaded', 'independentTab',
    'hostFailure', 'workerFailure', 'freshSession', 'heldRoundRolledBack']) {
    assert.equal(lifecycle[key], true, key);
  }
}
assert.ok(timeout.trial.timeout.some(row => row.phase === 'pre_match' && row.reason === 'timeout'));
assert.equal(timeout.trial.humanBench, true);
console.log('Verified both watched browser journeys and the deadline fallback.');
