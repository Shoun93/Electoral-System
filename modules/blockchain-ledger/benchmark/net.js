// NOT RUN against Fabric. Connection to fabric-samples/test-network. Key and certificate files are read where the
// network put them; nothing is copied.
'use strict';
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const grpc = require('@grpc/grpc-js');
const { connect, signers } = require('@hyperledger/fabric-gateway');
const { common, orderer } = require('@hyperledger/fabric-protos');

const CHANNEL = 'electionchannel';
const PORTS = { 1: 7051, 2: 9051, 3: 11051 };

// Options of bench.js and faults.js that describe the network.
const OPTIONS = {
  'test-network': { type: 'string', default: process.env.TEST_NETWORK },
  'org1-user': { type: 'string', default: 'Admin@org1.example.com' },
  'org2-user': { type: 'string', default: 'officer1@org2.example.com' }, // attribute role=counting_officer
  'org3-user': { type: 'string', default: 'supervisor1@org3.example.com' }, // attribute role=supervisor
  'timeout-ms': { type: 'string', default: '60000' },
};

const only = (dir) => path.join(dir, fs.readdirSync(dir)[0]);

function openNetwork(values) {
  const root = values['test-network'];
  if (!root) throw new Error('set --test-network or TEST_NETWORK to fabric-samples/test-network');
  const orgDir = (org) => path.join(root, 'organizations/peerOrganizations', `org${org}.example.com`);
  const deadline = () => ({ deadline: Date.now() + Number(values['timeout-ms']) });
  const open = new Map();

  // Identity of org `org`, through the gateway peer of org `via`.
  function network(org, via = org) {
    const key = `${org}/${via}`;
    if (!open.has(key)) {
      const msp = path.join(orgDir(org), 'users', values[`org${org}-user`], 'msp');
      const host = `peer0.org${via}.example.com`;
      const tlsCa = fs.readFileSync(path.join(orgDir(via), 'peers', host, 'tls/ca.crt'));
      const client = new grpc.Client(`localhost:${PORTS[via]}`, grpc.credentials.createSsl(tlsCa),
        { 'grpc.ssl_target_name_override': host });
      const gateway = connect({
        client,
        identity: { mspId: `Org${org}MSP`, credentials: fs.readFileSync(only(path.join(msp, 'signcerts'))) },
        signer: signers.newPrivateKeySigner(crypto.createPrivateKey(fs.readFileSync(only(path.join(msp, 'keystore'))))),
        evaluateOptions: deadline, endorseOptions: deadline, submitOptions: deadline, commitStatusOptions: deadline,
      });
      open.set(key, { gateway, client, network: gateway.getNetwork(CHANNEL) });
    }
    return open.get(key).network;
  }
  return {
    contract: (org, via) => network(org, via).getContract('ballot'),
    blockSettings: async () => decodeChannelConfig(
      await network(2).getContract('cscc').evaluateTransaction('GetChannelConfig', CHANNEL)),
    close: () => open.forEach(({ gateway, client }) => { gateway.close(); client.close(); }),
  };
}

// The values in force on the channel, not the ones in a configtx.yaml file.
function decodeChannelConfig(bytes) {
  const values = common.Config.deserializeBinary(bytes).getChannelGroup().getGroupsMap().get('Orderer').getValuesMap();
  const read = (name, type) => type.deserializeBinary(values.get(name).getValue_asU8());
  const size = read('BatchSize', orderer.BatchSize);
  return {
    consensusType: read('ConsensusType', orderer.ConsensusType).getType(),
    batchTimeout: read('BatchTimeout', orderer.BatchTimeout).getTimeout(),
    maxMessageCount: size.getMaxMessageCount(),
    absoluteMaxBytes: size.getAbsoluteMaxBytes(),
    preferredMaxBytes: size.getPreferredMaxBytes(),
  };
}

module.exports = { OPTIONS, openNetwork, decodeChannelConfig };
