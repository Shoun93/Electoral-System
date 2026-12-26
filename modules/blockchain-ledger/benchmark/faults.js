#!/usr/bin/env node
// NOT RUN. One fault case per call; see the README of the ledger module. A peer that is stopped is started again.
'use strict';
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const readline = require('node:readline/promises');
const { execFileSync } = require('node:child_process');
const { setTimeout: sleep } = require('node:timers/promises');
const { performance } = require('node:perf_hooks');
const { parseArgs } = require('node:util');
const lib = require('./lib');
const { OPTIONS, openNetwork } = require('./net');

async function main() {
  const { values } = parseArgs({ options: {
    ...OPTIONS,
    case: { type: 'string' },
    out: { type: 'string' },
    'stop-container': { type: 'string' }, // run docker stop/start on this container instead of asking
    'settle-seconds': { type: 'string', default: '15' },
  } });
  const spec = lib.CASES[values.case];
  if (!spec || !values.out) throw new Error(`--case <${Object.keys(lib.CASES).join('|')}> --out <folder outside Git>`);
  lib.requireOutsideGit(values.out);
  const named = values['stop-container'];
  if (named && named !== `peer0.org${spec.down}.example.com`) {
    throw new Error(`--stop-container does not match case ${values.case}`);
  }
  const change = async (verb, container) => {
    if (named) {
      execFileSync('docker', [verb, container], { stdio: 'inherit' });
    } else {
      const prompt = readline.createInterface({ input: process.stdin, output: process.stdout });
      await prompt.question(`Run in another terminal: docker ${verb} ${container}\nThen press Enter. `);
      prompt.close();
    }
    await sleep(Number(values['settle-seconds']) * 1000);
  };
  const net = openNetwork(values);
  try {
    const result = await lib.runFault(values.case, {
      contract: net.contract,
      stop: (c) => change('stop', c),
      start: (c) => change('start', c),
      seed: 'fault', runId: crypto.randomBytes(8).toString('hex'), now: () => performance.now(),
    });
    fs.mkdirSync(values.out, { recursive: true });
    const text = `${JSON.stringify({ finishedAt: new Date().toISOString(), ...result }, null, 2)}\n`;
    fs.writeFileSync(path.join(values.out, `fault-${values.case}-${Date.now()}.json`), text);
    process.stdout.write(text);
    if (result.verdict !== 'PASS') process.exitCode = 1;
  } finally {
    net.close();
  }
}

main().catch((e) => {
  console.error(e.message);
  process.exitCode = 1;
});
