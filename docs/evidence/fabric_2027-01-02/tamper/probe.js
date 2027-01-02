// probe.js read <danh sách> <kết quả> | write <số phiếu> <kết quả>. Chỉ ký thử (endorse) khi đọc, không gửi giao dịch.
'use strict';
const fs = require('node:fs'); const B = process.env.REPO + '/modules/blockchain-ledger/benchmark/';
const { OPTIONS, openNetwork } = require(B + 'net'); const lib = require(B + 'lib');
const values = Object.fromEntries(Object.entries(OPTIONS).map(([k, o]) => [k, o.default])); values['timeout-ms'] = '20000';
const text = (e) => [e.message, ...(e.details || []).map((d) => d.message)].join(' | ').slice(0, 400);
(async () => {
  const [mode, arg, out] = process.argv.slice(2); const net = openNetwork(values); const result = [];
  try {
    if (mode === 'write') {
      const id = String(Date.now());
      for (let n = 0; n < Number(arg); n++) {
        const r = lib.makeRecord('tamper', id, n);
        result.push({ commit: r.commit, ...await lib.submit(net.contract(2), 'RecordBallot', { arguments: [r.pseudoId, r.commit],
          transientData: { salt: r.salt, record: JSON.stringify({ pred: r.pred, conf: r.conf, imageSha256: r.imageSha }) },
          endorsingOrganizations: ['Org2MSP', 'Org3MSP'] }, () => performance.now()) });
      }
      console.log('ghi', result.filter((x) => x.ok).length, '/', result.length);
    } else {
      const sign = async (c, orgs) => { try { await net.contract(2).newProposal('GetBallotCommit', { arguments: [c], endorsingOrganizations: orgs }).endorse(); return 'ok'; } catch (e) { return text(e); } };
      for (const line of fs.readFileSync(arg, 'utf8').trim().split('\n')) {
        const [kind, c] = line.split(' '); const row = { kind, commit: c, read: {} };
        for (const o of [1, 2, 3]) try { row.read[o] = Buffer.from(await net.contract(o).evaluateTransaction('GetBallotCommit', c)).toString(); } catch (e) { row.read[o] = 'ERR ' + text(e); }
        row.sign12 = await sign(c, ['Org1MSP', 'Org2MSP']); row.sign23 = await sign(c, ['Org2MSP', 'Org3MSP']); result.push(row);
      }
      for (const k of new Set(result.map((r) => r.kind))) {
        const R = result.filter((r) => r.kind === k); const n = (f) => `${R.filter(f).length}/${R.length}`;
        console.log(k, '| Org1 khác Org2:', n((r) => r.read[1] !== r.read[2]), '| Org2 = Org3, đúng:', n((r) => r.read[2] === r.read[3] && r.read[2].includes(r.commit) && r.read[2].includes('Org2MSP')), '| Org1+Org2 ký được:', n((r) => r.sign12 === 'ok'), '| Org2+Org3 ký được:', n((r) => r.sign23 === 'ok'));
      }
    }
  } finally { net.close(); fs.writeFileSync(out, JSON.stringify(result, null, 1)); }
})().catch((e) => { console.error(text(e)); process.exitCode = 1; });
