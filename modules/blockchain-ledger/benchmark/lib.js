// NOT RUN against Fabric. Logic of the benchmark and of the fault cases; standard library only.
// `contract(org, via)` returns a fabric-gateway Contract of identity `org` through the gateway peer of org `via`.
'use strict';
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');

const sha256 = (...parts) => crypto.createHash('sha256').update(Buffer.concat(parts.map((p) => Buffer.from(p)))).digest();

// Khớp computeCommit trong main.go và commit_hash trong commitment.py; conf đã ở dạng %.4f.
const commit = (salt, pseudoId, pred, conf, imageSha) => sha256(salt, `${pseudoId}|${pred}|${conf}|${imageSha}`).toString('hex');

// Merkle v2 như merkle.py: lá 0x00, nút 0x01, nút lẻ đẩy lên.
function merkleRoot(refs) {
  let level = refs.map((r) => sha256([0], Buffer.from(r, 'hex')));
  while (level.length > 1) {
    const next = [];
    for (let i = 0; i + 1 < level.length; i += 2) next.push(sha256([1], level[i], level[i + 1]));
    if (level.length % 2) next.push(level.at(-1));
    level = next;
  }
  return level[0].toString('hex');
}

const PREDS = ['valid', 'blank', 'erased', 'wrong_mark', 'multi_mark'];

// Synthetic only. The salt is derived, not secret, so a run can be repeated from seed and run id.
function makeRecord(seed, runId, n) {
  const h = (field) => sha256(`${seed}|${runId}|${n}|${field}`);
  const pseudoId = h('id').subarray(0, 16).toString('hex');
  const pred = PREDS[h('pred')[0] % PREDS.length];
  const conf = ((h('conf').readUInt32BE(0) % 10001) / 10000).toFixed(4);
  const imageSha = h('image').toString('hex');
  const salt = h('salt');
  return { pseudoId, pred, conf, imageSha, salt, commit: commit(salt, pseudoId, pred, conf, imageSha) };
}

// Nearest rank: always one of the measured values.
function percentile(values, p) {
  if (!values.length) return null;
  const sorted = [...values].sort((a, b) => a - b);
  return sorted[Math.max(0, Math.ceil((p / 100) * sorted.length) - 1)];
}

const tps = (committed, elapsedMs) => (elapsedMs > 0 ? committed / (elapsedMs / 1000) : null);

function summarise(records, elapsedMs) {
  const ok = records.filter((r) => r.ok);
  const failed = {};
  const errorSamples = {};
  for (const r of records.filter((x) => !x.ok)) {
    const key = `${r.stage}:${r.code}`;
    failed[key] = (failed[key] || 0) + 1;
    errorSamples[key] ??= r.message;
  }
  const spread = (field) => Object.fromEntries([50, 95, 99].map((p) => [`p${p}`, percentile(ok.map((r) => r[field]), p)]));
  return {
    submitted: records.length, committed: ok.length, failed, errorSamples, elapsedMs, tps: tps(ok.length, elapsedMs),
    latencyMs: { endorse: spread('endorseMs'), submitToCommit: spread('submitCommitMs'), total: spread('totalMs') },
  };
}

const GRPC = ['OK', 'CANCELLED', 'UNKNOWN', 'INVALID_ARGUMENT', 'DEADLINE_EXCEEDED', 'NOT_FOUND', 'ALREADY_EXISTS',
  'PERMISSION_DENIED', 'RESOURCE_EXHAUSTED', 'FAILED_PRECONDITION', 'ABORTED', 'OUT_OF_RANGE', 'UNIMPLEMENTED', 'INTERNAL',
  'UNAVAILABLE', 'DATA_LOSS', 'UNAUTHENTICATED'];
const VALIDATION = { 10: 'ENDORSEMENT_POLICY_FAILURE', 11: 'MVCC_READ_CONFLICT', 12: 'PHANTOM_READ_CONFLICT' };
// GatewayError giữ thông báo của chaincode trong details, không phải trong message.
const errorText = (e) => [e.message, ...(e.details || []).map((d) => d.message)].join(' ');

// One transaction. It never throws: a failure is a record with the stage and the code.
// Stage 'commit-status' or 'submit' means the outcome is not known.
async function submit(contract, name, options, now) {
  const start = now();
  let stage = 'endorse';
  const fail = (code, message, orgs = []) => ({ ok: false, stage, code, message, orgs, totalMs: now() - start });
  try {
    const transaction = await contract.newProposal(name, options).endorse();
    const endorsed = now();
    stage = 'submit';
    const submitted = await transaction.submit();
    stage = 'commit-status';
    const status = await submitted.getStatus();
    const end = now();
    if (!status.successful) {
      stage = 'commit';
      return fail(VALIDATION[status.code] || `TXCODE_${status.code}`, 'transaction invalidated at commit');
    }
    return { ok: true, endorseMs: endorsed - start, submitCommitMs: end - endorsed, totalMs: end - start };
  } catch (e) {
    return fail(GRPC[e.code] || e.name, errorText(e), (e.details || []).map((d) => d.mspId));
  }
}

// Transient data is sent only to the two members of BallotPrivate.
const recordBallot = (contract, r, now, orgs = ['Org2MSP', 'Org3MSP']) => submit(contract, 'RecordBallot', {
  arguments: [r.pseudoId, r.commit],
  transientData: { salt: r.salt, record: JSON.stringify({ pred: r.pred, conf: r.conf, imageSha256: r.imageSha }) },
  endorsingOrganizations: orgs,
}, now);

async function pool(items, concurrency, fn, now) {
  const results = new Array(items.length);
  let next = 0;
  const start = now();
  await Promise.all(Array.from({ length: Math.min(concurrency, items.length) }, async () => {
    while (next < items.length) {
      const i = next++;
      results[i] = await fn(items[i]);
    }
  }));
  return { results, elapsedMs: now() - start };
}

// "Batch size" is the number of ballots in one expected set: CommitBatch is disabled (B03).
async function runWorkload(contract, { sizes, sets, repetitions, warmup, concurrency, seed, runId, now, measureState, onRun }) {
  const counting = contract(2);
  const supervisor = contract(3);
  let n = 0;
  const records = (count) => Array.from({ length: count }, () => makeRecord(seed, runId, n++));
  const phase = async (items, fn) => {
    const { results, elapsedMs } = await pool(items, concurrency, fn, now);
    return { results, summary: summarise(results, elapsedMs) };
  };

  if (warmup) {
    const { summary } = await phase(records(warmup), (r) => recordBallot(counting, r, now));
    if (!summary.committed) throw new Error(`warm-up: nothing committed ${JSON.stringify(summary.errorSamples)}`);
  }
  const runs = [];
  for (const size of sizes) {
    for (let repetition = 1; repetition <= repetitions; repetition++) {
      const worldStateBefore = await measureState();
      const groups = Array.from({ length: sets }, () => ({ items: records(size) }));
      const recorded = await phase(groups.flatMap((g) => g.items), (r) => recordBallot(counting, r, now));
      groups.forEach((g, i) => {
        g.complete = recorded.results.slice(i * size, (i + 1) * size).every((x) => x.ok);
        g.setId = `set_${sha256(`${seed}|${runId}|set|${g.items[0].commit}`).subarray(0, 16).toString('hex')}`;
        g.refs = g.items.map((r) => r.commit).sort();
      });
      const registered = await phase(groups.filter((g) => g.complete), async (g) => {
        const result = await submit(counting, 'RegisterExpectedBallots', { arguments: [g.setId, JSON.stringify(g.refs)] }, now);
        g.registered = result.ok;
        return result;
      });
      const locked = await phase(groups.filter((g) => g.registered), (g) => submit(supervisor, 'LockExpectedSet',
        { arguments: [g.setId, String(g.refs.length), merkleRoot(g.refs)] }, now));
      const run = {
        batchSize: size, repetition, sets, setsSkipped: groups.filter((g) => !g.complete).length,
        worldStateBefore, worldStateAfter: await measureState(),
        phases: { RecordBallot: recorded.summary, RegisterExpectedBallots: registered.summary, LockExpectedSet: locked.summary },
      };
      runs.push(run);
      onRun(run);
    }
  }
  return runs;
}

const PEER = (org) => `peer0.org${org}.example.com`;
const CASES = {
  'org2-down': { down: 2, via: 3, expected: 'RecordBallot is not committed while the Org2 peer is stopped' },
  'org3-down': { down: 3, via: 2, expected: 'RecordBallot is not committed while the Org3 peer is stopped' },
  'org2-only': { via: 2, expected: 'RecordBallot endorsed by Org2 alone is not committed' },
  'org1-read': { via: 2, expected: 'VerifyBallot by an Org1 identity is refused by the chaincode' },
};

// The only failures that count as the expected rejection. Any other failure may have an unrelated cause.
function expectedRejection({ down }, write) {
  if (write.stage === 'commit') return write.code === 'ENDORSEMENT_POLICY_FAILURE';
  if (!down || write.stage !== 'endorse') return false;
  const org = `Org${down}MSP`;
  // Gateway: no peer of the stopped org, or its endorsement failed; peer: private data not disseminated.
  return write.orgs.includes(org) || write.message.includes('required to disseminate')
    || (write.message.includes('failed to find any endorsing peers') && write.message.includes(org));
}

// PASS needs a healthy control first and the expected rejection; anything unclear is INCONCLUSIVE.
async function runFault(name, { contract, stop, start, seed, runId, now }) {
  const spec = CASES[name];
  if (!spec) throw new Error(`unknown case ${name}; one of ${Object.keys(CASES).join(', ')}`);
  const counting = contract(2, spec.via);
  const report = (verdict, observed) => ({ case: name, expected: spec.expected, observed, verdict });

  const control = makeRecord(seed, runId, `${name}-control`);
  const healthy = await recordBallot(counting, control, now);
  if (!healthy.ok) return report('INCONCLUSIVE', { control: healthy });

  if (name === 'org1-read') {
    let answer;
    try {
      answer = String(Buffer.from(await contract(3).evaluateTransaction('VerifyBallot', control.pseudoId)));
    } catch (e) {
      answer = errorText(e);
    }
    if (answer !== 'true') return report('INCONCLUSIVE', { control: `Org3 supervisor: ${answer}` });
    try {
      await contract(1).evaluateTransaction('VerifyBallot', control.pseudoId);
      return report('FAIL', { org1: 'the call was answered' });
    } catch (e) {
      const text = errorText(e);
      return report(text.includes('không được phép xác minh') ? 'PASS' : 'INCONCLUSIVE', { org1: text });
    }
  }

  const probe = makeRecord(seed, runId, `${name}-probe`);
  let write;
  try {
    if (spec.down) await stop(PEER(spec.down));
    write = await recordBallot(counting, probe, now, spec.down ? undefined : ['Org2MSP']);
  } finally {
    if (spec.down) await start(PEER(spec.down));
  }
  if (write.ok) return report('FAIL', { write });
  if (write.stage !== 'endorse' && write.stage !== 'commit') return report('INCONCLUSIVE', { write });
  try {
    await counting.evaluateTransaction('GetBallotCommit', probe.commit);
    return report('FAIL', { write, ledger: 'the commitment is on the ledger' });
  } catch (e) {
    const absent = errorText(e).includes('không có commit');
    return report(absent && expectedRejection(spec, write) ? 'PASS' : 'INCONCLUSIVE', { write, ledger: errorText(e) });
  }
}

function requireOutsideGit(dir) {
  for (let d = path.resolve(dir); ; d = path.dirname(d)) {
    if (fs.existsSync(path.join(d, '.git'))) throw new Error(`--out must be outside Git: ${d} is a work tree`);
    if (d === path.dirname(d)) return;
  }
}

module.exports = { commit, merkleRoot, makeRecord, percentile, tps, summarise, submit, runWorkload, runFault, CASES,
  requireOutsideGit };
