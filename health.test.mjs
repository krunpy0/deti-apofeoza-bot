import test from 'node:test';
import assert from 'node:assert/strict';
import { once } from 'node:events';
import { healthServer } from './health.mjs';

test('health endpoint', async t => {
  const server = healthServer().listen(0, '127.0.0.1');
  t.after(() => server.close());
  await once(server, 'listening');
  const base = 'http://127.0.0.1:' + server.address().port;
  const response = await fetch(base + '/health');
  assert.equal(response.status, 200);
  assert.deepEqual(await response.json(), { status: 'ok' });
  assert.equal((await fetch(base + '/health', { method: 'HEAD' })).status, 200);
  assert.equal((await fetch(base + '/health', { method: 'POST' })).status, 405);
  assert.equal((await fetch(base + '/')).status, 404);
});
