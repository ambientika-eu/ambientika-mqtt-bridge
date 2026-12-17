'use strict';
// Rules for what a tap in the Home app sends to the bridge. Run with: npm test
const test = require('node:test');
const assert = require('node:assert/strict');
const { decide, fanPercent, fanStep, serialOfZoneMaster, MODES } = require('../src/index.js').logic;

test('off is the mode Off, and nothing is sent to a unit that is off already', () => {
  assert.deepEqual(decide('Smart', 'Smart', { active: false }), { operating_mode: 'Off' });
  assert.equal(decide('Off', 'Smart', { active: false }), null);
  // a slider pulled to 0 writes speed 0, with or without "inactive"
  assert.deepEqual(decide('ManualHeatRecovery', undefined, { percent: 0, active: false }), { operating_mode: 'Off' });
  assert.deepEqual(decide('ManualHeatRecovery', undefined, { percent: 0 }), { operating_mode: 'Off' });
});

test('on returns to the last mode, Smart when there is none', () => {
  assert.deepEqual(decide('Off', 'Night', { active: true }), { operating_mode: 'Night' });
  assert.deepEqual(decide('Off', undefined, { active: true }), { operating_mode: 'Smart' });
  assert.deepEqual(decide('Off', 'Off', { active: true }), { operating_mode: 'Smart' });
  assert.deepEqual(decide(undefined, undefined, { active: true }), { operating_mode: 'Smart' });
  assert.equal(decide('Smart', 'Smart', { active: true }), null);
});

test('automatic is Smart, unless the unit runs in Auto already', () => {
  assert.deepEqual(decide('ManualHeatRecovery', 'Smart', { auto: true }), { operating_mode: 'Smart' });
  assert.deepEqual(decide('Off', 'Night', { auto: true, active: true }), { operating_mode: 'Smart' });
  assert.equal(decide('Auto', 'Auto', { auto: true }), null);
  assert.equal(decide('Smart', 'Smart', { auto: true }), null);
});

test('a fan step leaves the modes in which the unit chooses the step itself', () => {
  for (const mode of ['Smart', 'Auto', 'Night', 'AwayHome', 'Surveillance']) {
    assert.deepEqual(decide(mode, mode, { percent: 100 }), { operating_mode: 'ManualHeatRecovery', fan_speed: 'High' });
  }
  for (const mode of ['ManualHeatRecovery', 'Expulsion', 'Intake', 'TimedExpulsion', 'MasterSlaveFlow', 'SlaveMasterFlow']) {
    assert.deepEqual(decide(mode, mode, { percent: 20 }), { fan_speed: 'Low' });
  }
  // from off: the last manual mode, else manual heat recovery
  assert.deepEqual(decide('Off', 'Expulsion', { percent: 50, active: true }), { operating_mode: 'Expulsion', fan_speed: 'Medium' });
  assert.deepEqual(decide('Off', 'Smart', { percent: 50, active: true }), { operating_mode: 'ManualHeatRecovery', fan_speed: 'Medium' });
});

test('manual without a fan step', () => {
  assert.deepEqual(decide('Smart', 'Smart', { auto: false }), { operating_mode: 'ManualHeatRecovery' });
  assert.equal(decide('Expulsion', 'Expulsion', { auto: false }), null);
});

test('every command names a mode the bridge accepts', () => {
  const wants = [{ active: true }, { active: false }, { auto: true }, { auto: false }, { percent: 1 }, { percent: 66 }, { percent: 100 },
    { active: true, percent: 40 }, { active: true, auto: true }, { percent: 0 }];
  for (const current of [...MODES, undefined, 'Standby', 'SomethingNew']) {
    for (const last of [...MODES, undefined]) {
      for (const w of wants) {
        const cmd = decide(current, last, w);
        if (cmd && cmd.operating_mode !== undefined) assert.ok(MODES.includes(cmd.operating_mode), JSON.stringify([current, last, w, cmd]));
        if (cmd && cmd.fan_speed !== undefined) assert.ok(['Low', 'Medium', 'High'].includes(cmd.fan_speed));
      }
    }
  }
});

test('fan steps', () => {
  assert.deepEqual([1, 33, 34, 66, 67, 100].map(fanStep), ['Low', 'Low', 'Medium', 'Medium', 'High', 'High']);
  assert.deepEqual(['Low', 'Night', 'Medium', 'High', 'Turbo', undefined].map(fanPercent), [33, 33, 66, 100, 100, 66]);
  for (const s of ['Low', 'Medium', 'High']) assert.equal(fanStep(fanPercent(s)), s);
});

test('zone Master as the bridge names it', () => {
  assert.equal(serialOfZoneMaster('Flur (A0B1C2D3E402)'), 'A0B1C2D3E402');
  assert.equal(serialOfZoneMaster('Bad (oben) (A0B1C2D3E405)'), 'A0B1C2D3E405');
  assert.equal(serialOfZoneMaster(null), null);
  assert.equal(serialOfZoneMaster('Flur'), null);
});
