// NOT RUN against Fabric. Needs `npm ci`; skipped without node_modules.
'use strict';
const test = require('node:test');
const assert = require('node:assert');

let deps = true;
try { require.resolve('@hyperledger/fabric-protos'); } catch { deps = false; }

test('block settings are decoded from a channel configuration', { skip: !deps && 'run npm ci' }, () => {
  const { common, orderer } = require('@hyperledger/fabric-protos');
  const { decodeChannelConfig } = require('./net');
  const group = new common.ConfigGroup();
  const add = (name, message) => {
    const value = new common.ConfigValue();
    value.setValue(message.serializeBinary());
    group.getValuesMap().set(name, value);
  };
  const size = new orderer.BatchSize();
  size.setMaxMessageCount(3);
  size.setAbsoluteMaxBytes(4);
  size.setPreferredMaxBytes(5);
  const timeout = new orderer.BatchTimeout();
  timeout.setTimeout('9s');
  const type = new orderer.ConsensusType();
  type.setType('x');
  add('BatchSize', size);
  add('BatchTimeout', timeout);
  add('ConsensusType', type);
  const root = new common.ConfigGroup();
  root.getGroupsMap().set('Orderer', group);
  const config = new common.Config();
  config.setChannelGroup(root);
  assert.deepStrictEqual(decodeChannelConfig(config.serializeBinary()),
    { consensusType: 'x', batchTimeout: '9s', maxMessageCount: 3, absoluteMaxBytes: 4, preferredMaxBytes: 5 });
});
