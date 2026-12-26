#!/usr/bin/env node
// NOT RUN. Benchmark of RecordBallot, RegisterExpectedBallots and LockExpectedSet; see the README of the ledger module.
// CommitBatch is disabled (B03), so its benchmark is BLOCKED.
'use strict';
const crypto = require('node:crypto');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { execFileSync } = require('node:child_process');
const { performance } = require('node:perf_hooks');
const { parseArgs } = require('node:util');
const lib = require('./lib');
const { OPTIONS, openNetwork } = require('./net');
const pkg = require('./package.json');

const attempt = (command, args) => {
  try {
    return execFileSync(command, args, { encoding: 'utf8' }).trim();
  } catch (e) {
    return `not measured: ${e.message}`;
  }
};

async function main() {
  const { values } = parseArgs({ options: {
    ...OPTIONS,
    out: { type: 'string' },
    sizes: { type: 'string', default: '10,20,50,100' },
    sets: { type: 'string', default: '5' },
    repetitions: { type: 'string', default: '3' },
    warmup: { type: 'string', default: '20' },
    concurrency: { type: 'string', default: '5' },
    seed: { type: 'string', default: '1' },
  } });
  if (!values.out) throw new Error('--out <folder outside Git> is required');
  lib.requireOutsideGit(values.out);
  const integer = (name, min) => {
    const n = Number(values[name]);
    if (!Number.isInteger(n) || n < min) throw new Error(`--${name} must be an integer >= ${min}`);
    return n;
  };
  const sizes = values.sizes.split(',').map(Number);
  if (!sizes.every((n) => Number.isInteger(n) && n >= 1 && n <= 100)) throw new Error('--sizes: 1 to 100 (chaincode limit)');
  const settings = { sizes, sets: integer('sets', 1), repetitions: integer('repetitions', 1), warmup: integer('warmup', 0),
    concurrency: integer('concurrency', 1), seed: values.seed, runId: crypto.randomBytes(8).toString('hex') };

  const net = openNetwork(values);
  try {
    const output = {
      startedAt: new Date().toISOString(),
      note: 'batchSize = ballots in one expected set; CommitBatch benchmark BLOCKED (B03)',
      settings,
      environment: {
        node: process.version, packages: pkg.dependencies, os: `${os.type()} ${os.release()} ${os.arch()}`,
        cpu: os.cpus()[0]?.model, cpus: os.cpus().length, memoryBytes: os.totalmem(),
        // Image của test-network gắn thẻ latest: hỏi chính chương trình để biết phiên bản.
        peerVersions: [1, 2, 3].map((org) => attempt('docker', ['exec', `peer0.org${org}.example.com`, 'peer', 'version'])),
        containers: attempt('docker', ['ps', '--format', '{{.Names}} {{.Image}}']).split('\n'),
        repositoryCommit: attempt('git', ['-C', __dirname, 'rev-parse', 'HEAD']),
        channel: await net.blockSettings(),
      },
      // Size on disk of the LevelDB folder, all channels of the peer together; not the logical size of the state.
      worldStateUnit: 'KiB on disk (du -sk stateLeveldb)',
      runs: [],
    };
    fs.mkdirSync(values.out, { recursive: true });
    const file = path.join(values.out, `benchmark-${settings.runId}.json`);
    const save = () => fs.writeFileSync(file, `${JSON.stringify(output, null, 2)}\n`);
    await lib.runWorkload(net.contract, {
      ...settings,
      now: () => performance.now(),
      measureState: async () => Object.fromEntries([1, 2, 3].map((org) => {
        const text = attempt('docker', ['exec', `peer0.org${org}.example.com`, 'du', '-sk',
          '/var/hyperledger/production/ledgersData/stateLeveldb']);
        return [`org${org}`, /^\d+\s/.test(text) ? Number.parseInt(text, 10) : text];
      })),
      onRun: (run) => {
        output.runs.push(run);
        save();
        console.log(`done: batch size ${run.batchSize}, repetition ${run.repetition}`);
      },
    });
    console.log(file);
  } finally {
    net.close();
  }
}

main().catch((e) => {
  console.error(e.message);
  process.exitCode = 1;
});
