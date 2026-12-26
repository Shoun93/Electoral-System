// NOT RUN against Fabric: a fake gateway object stands in for the SDK, so only the control flow is tested.
'use strict';
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const crypto = require('node:crypto');
const lib = require('./lib');

test('commitment vector shared with commitment.py and main_test.go', () => {
  assert.strictEqual(lib.commit(Buffer.from('k'.repeat(32)), 'ab'.repeat(16), 'valid', '0.9823', 'cd'.repeat(32)),
    'cbb6bef131f0adf80dd5a53b9d458a0ea9ac09900675af50479834b432be790a');
});

test('merkle root vectors shared with merkle.py and Go', () => {
  const vectors = JSON.parse(fs.readFileSync(path.join(__dirname, '../../../testdata/merkle_v2_vectors.json'), 'utf8'));
  for (const { n, root } of vectors.valid) {
    const leaves = Array.from({ length: n }, (_, i) => crypto.createHash('sha256').update(String(i)).digest('hex'));
    assert.strictEqual(lib.merkleRoot(leaves), root, `n=${n}`);
  }
});

test('percentile is nearest rank, tps counts committed only', () => {
  const v = Array.from({ length: 100 }, (_, i) => 100 - i);
  assert.deepStrictEqual([50, 95, 99].map((p) => lib.percentile(v, p)), [50, 95, 99]);
  assert.strictEqual(lib.percentile([7], 99), 7);
  assert.strictEqual(lib.percentile([], 50), null);
  assert.strictEqual(lib.tps(30, 2000), 15);
  assert.strictEqual(lib.tps(0, 0), null);
  const s = lib.summarise([{ ok: true, endorseMs: 1, submitCommitMs: 2, totalMs: 3 },
    { ok: false, stage: 'commit', code: 'MVCC_READ_CONFLICT', totalMs: 900 }], 1000);
  assert.deepStrictEqual([s.submitted, s.committed, s.failed, s.tps, s.latencyMs.total.p99],
    [2, 1, { 'commit:MVCC_READ_CONFLICT': 1 }, 1, 3]);
});

test('records depend on seed and run id and match the chaincode formats', () => {
  const a = lib.makeRecord('1', 'r', 0);
  assert.deepStrictEqual(a, lib.makeRecord('1', 'r', 0));
  assert.notStrictEqual(a.commit, lib.makeRecord('1', 'r2', 0).commit);
  assert.match(a.pseudoId, /^[0-9a-f]{32}$/);
  assert.match(a.conf, /^(0\.\d{4}|1\.0000)$/);
  assert.strictEqual(a.salt.length, 32);
});

// The fake keeps a set of commits and fails where a test tells it to.
function fakeNet(rule = () => null) {
  const ledger = new Set();
  const calls = [];
  const down = new Set();
  const grpcError = (code, message, details) => Object.assign(new Error(message), { code, details });
  const contract = (org, via = org) => ({
    newProposal: (name, options) => ({
      endorse: async () => {
        calls.push({ org, via, name, options });
        const forced = rule({ org, via, name, options, down });
        if (forced?.stage === 'endorse') throw grpcError(forced.code, forced.message || 'forced', forced.details);
        return {
          submit: async () => ({
            getStatus: async () => {
              if (forced?.stage === 'commit-status') throw grpcError(4, 'deadline');
              if (forced?.stage === 'commit') return { successful: false, code: forced.code };
              if (name === 'RecordBallot') ledger.add(options.arguments[1]);
              return { successful: true, code: 0 };
            },
          }),
        };
      },
    }),
    evaluateTransaction: async (name, arg) => {
      if (name === 'GetBallotCommit') {
        if (!ledger.has(arg)) throw grpcError(2, `không có commit ${arg}`);
        return Buffer.from('{}');
      }
      const forced = rule({ org, via, name, down });
      if (forced) throw grpcError(2, forced.message);
      return Buffer.from('true');
    },
  });
  return { contract, calls, down, ledger };
}
const stoppedOrg = (down) => `Org${[...down][0].match(/org(\d)/)[1]}MSP`;
const peersMustBeUp = ({ name, down }) => (name === 'RecordBallot' && down.size
  ? { stage: 'endorse', code: 14, message: `failed to find any endorsing peers for org(s): ${stoppedOrg(down)}` } : null);
const org1Refused = ({ org, name }) => (name === 'VerifyBallot' && org === 1 ? { message: 'không được phép xác minh phiếu' } : null);
const run = (name, net, extra = {}) => lib.runFault(name, {
  contract: net.contract,
  stop: async (c) => net.down.add(c),
  start: async (c) => net.down.delete(c),
  seed: '1', runId: 'r', now: () => 0, ...extra,
});

test('workload: phases, endorsing orgs, lock by Org3 with the client root', async () => {
  const net = fakeNet();
  const runs = [];
  await lib.runWorkload(net.contract, { sizes: [3], sets: 2, repetitions: 2, warmup: 1, concurrency: 2, seed: '1',
    runId: 'r', now: () => 0, measureState: async () => 'm', onRun: (r) => runs.push(r) });
  assert.strictEqual(runs.length, 2);
  assert.deepStrictEqual([runs[0].phases.RecordBallot.committed, runs[0].phases.RegisterExpectedBallots.committed,
    runs[0].phases.LockExpectedSet.committed, runs[0].worldStateBefore], [6, 2, 2, 'm']);
  const record = net.calls.find((c) => c.name === 'RecordBallot');
  assert.deepStrictEqual(record.options.endorsingOrganizations, ['Org2MSP', 'Org3MSP']);
  assert.deepStrictEqual(Object.keys(record.options.transientData), ['salt', 'record']);
  const lock = net.calls.find((c) => c.name === 'LockExpectedSet');
  const register = net.calls.find((c) => c.name === 'RegisterExpectedBallots');
  assert.strictEqual(lock.org, 3);
  assert.strictEqual(lock.options.arguments[2], lib.merkleRoot(JSON.parse(register.options.arguments[1])));
  assert.strictEqual(new Set(net.ledger).size, 13); // 1 warm-up + 2 repetitions * 6, no id reused
});

test('workload: a set with a failed ballot is neither registered nor locked', async () => {
  let n = 0;
  const net = fakeNet(({ name }) => (name === 'RecordBallot' && n++ === 0 ? { stage: 'commit', code: 11 } : null));
  const [r] = await lib.runWorkload(net.contract, { sizes: [2], sets: 2, repetitions: 1, warmup: 0, concurrency: 1,
    seed: '1', runId: 'r', now: () => 0, measureState: async () => null, onRun: () => {} });
  assert.deepStrictEqual([r.setsSkipped, r.phases.LockExpectedSet.submitted, r.phases.RecordBallot.failed],
    [1, 1, { 'commit:MVCC_READ_CONFLICT': 1 }]);
});

test('workload stops when nothing commits in the warm-up', async () => {
  const net = fakeNet(() => ({ stage: 'endorse', code: 14 }));
  await assert.rejects(lib.runWorkload(net.contract, { sizes: [2], sets: 1, repetitions: 1, warmup: 2, concurrency: 1,
    seed: '1', runId: 'r', now: () => 0, measureState: async () => null, onRun: () => {} }), /UNAVAILABLE/);
});

test('peer down: write fails, peer is started again, other peer is the gateway', async () => {
  for (const [name, via] of [['org2-down', 3], ['org3-down', 2]]) {
    const net = fakeNet(peersMustBeUp);
    const result = await run(name, net);
    assert.strictEqual(result.verdict, 'PASS', name);
    assert.strictEqual(net.down.size, 0);
    assert.ok(net.calls.every((c) => c.via === via));
  }
});

test('a write that commits is a FAIL; a broken control or unknown outcome is never a PASS', async () => {
  assert.strictEqual((await run('org2-down', fakeNet())).verdict, 'FAIL');
  assert.strictEqual((await run('org2-only', fakeNet())).verdict, 'FAIL');
  const broken = fakeNet(() => ({ stage: 'endorse', code: 14 }));
  assert.strictEqual((await run('org3-down', broken)).verdict, 'INCONCLUSIVE');
  assert.strictEqual(broken.down.size, 0);
  const unknown = fakeNet(({ down }) => (down.size ? { stage: 'commit-status' } : null));
  assert.strictEqual((await run('org3-down', unknown)).verdict, 'INCONCLUSIVE');
});

test('peer down: only a rejection tied to the stopped org is a PASS', async () => {
  const cases = [
    ['PASS', { stage: 'endorse', code: 10, details: [{ mspId: 'Org3MSP', message: 'connection refused' }] }],
    ['PASS', { stage: 'endorse', code: 10, details: [{ mspId: 'Org2MSP', message: 'required to disseminate to at least 1 peers' }] }],
    ['PASS', { stage: 'commit', code: 10 }],
    ['INCONCLUSIVE', { stage: 'endorse', code: 4 }],
    ['INCONCLUSIVE', { stage: 'endorse', code: 10, details: [{ mspId: 'Org2MSP', message: 'role' }] }],
    ['INCONCLUSIVE', { stage: 'endorse', code: 14, message: 'failed to find any endorsing peers for org(s): Org2MSP' }],
    ['INCONCLUSIVE', { stage: 'commit', code: 11 }],
  ];
  for (const [verdict, forced] of cases) {
    const net = fakeNet(({ down }) => (down.size ? forced : null));
    assert.strictEqual((await run('org3-down', net)).verdict, verdict, JSON.stringify(forced));
  }
});

test('a refused write whose commitment is on the ledger is a FAIL', async () => {
  const net = fakeNet(peersMustBeUp);
  const contract = (org, via) => ({ ...net.contract(org, via), evaluateTransaction: async () => Buffer.from('{}') });
  assert.strictEqual((await run('org3-down', { ...net, contract })).verdict, 'FAIL');
});

test('org2-only: a failure that is not the policy rejection is INCONCLUSIVE', async () => {
  for (const forced of [{ stage: 'endorse', code: 14 }, { stage: 'endorse', code: 4 }, { stage: 'commit', code: 11 }]) {
    const net = fakeNet(({ options }) => (options?.endorsingOrganizations?.length === 1 ? forced : null));
    assert.strictEqual((await run('org2-only', net)).verdict, 'INCONCLUSIVE', JSON.stringify(forced));
  }
});

test('no healthy control, no stop and no PASS; an unknown outcome is not judged by the ledger', async () => {
  const gone = fakeNet(() => ({ stage: 'endorse', code: 14, message: 'failed to find any endorsing peers for org(s): Org3MSP' }));
  let stops = 0;
  assert.strictEqual((await run('org3-down', gone, { stop: async () => stops++ })).verdict, 'INCONCLUSIVE');
  assert.strictEqual(stops, 0);
  const net = fakeNet(({ down }) => (down.size ? { stage: 'commit-status' } : null));
  const contract = (org, via) => ({ ...net.contract(org, via), evaluateTransaction: async () => Buffer.from('{}') });
  assert.strictEqual((await run('org3-down', { ...net, contract })).verdict, 'INCONCLUSIVE');
});

test('a ledger check that fails is INCONCLUSIVE and the peer is started again', async () => {
  const net = fakeNet();
  let writes = 0;
  const contract = (org, via) => {
    const c = net.contract(org, via);
    return { ...c, evaluateTransaction: async () => { throw writes++; },
      newProposal: (...a) => (net.down.size ? { endorse: async () => { throw Object.assign(new Error('x'), { code: 9 }); } } : c.newProposal(...a)) };
  };
  assert.strictEqual((await run('org2-down', { ...net, contract })).verdict, 'INCONCLUSIVE');
  assert.strictEqual(net.down.size, 0);
});

test('Org2 alone is refused; Org1 may not verify', async () => {
  const policy = fakeNet(({ options }) => (options?.endorsingOrganizations?.length === 1 ? { stage: 'commit', code: 10 } : null));
  assert.strictEqual((await run('org2-only', policy)).verdict, 'PASS');
  assert.strictEqual((await run('org1-read', fakeNet(org1Refused))).verdict, 'PASS');
  assert.strictEqual((await run('org1-read', fakeNet())).verdict, 'FAIL');
  const other = fakeNet(({ org, name }) => (name === 'VerifyBallot' && org === 1 ? { message: 'connection reset' } : null));
  assert.strictEqual((await run('org1-read', other)).verdict, 'INCONCLUSIVE');
});

test('results folder must be outside Git', () => {
  const tree = fs.mkdtempSync(path.join(os.tmpdir(), 'ballot-git-'));
  fs.mkdirSync(path.join(tree, '.git'));
  assert.throws(() => lib.requireOutsideGit(path.join(tree, 'out')), /Git/);
  lib.requireOutsideGit(path.join(os.tmpdir(), 'ballot-bench-none', 'x'));
});
