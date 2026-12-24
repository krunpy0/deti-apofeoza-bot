import test from 'node:test';
import assert from 'node:assert/strict';
import { parseEnv } from 'node:util';
import { readFileSync, mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { config, handler } from './bot.mjs';

const settings = config({...parseEnv(readFileSync('.env.example', 'utf8')),
  BOT_TOKEN:'12:abc', CHANNEL_ID:'-100123', ADMIN_USERNAME:'@admin'});
const message = {chat:{id:-99}, message_id:7, sender_chat:{id:-100123}, is_automatic_forward:true};

test('reply and buttons', async () => {
  const sent = [];
  const handle = handler(settings, body => sent.push(body), ':memory:');
  await handle({message});
  await handle({message});
  assert.equal(sent.length, 1);
  assert.equal(sent[0].chat_id, -99);
  assert.equal(sent[0].reply_parameters.message_id, 7);
  assert.equal(sent[0].text, 'Полезные ссылки');
  assert.deepEqual(sent[0].reply_markup.inline_keyboard.flat().map(b => b.url),
    ['https://detiapofeoza.ru','https://vk.ru/childrenofapotheosis','https://www.youtube.com/@deti_apofeoza','https://t.me/admin']);
});
test('ignore edits, manual forwards and other channels', async () => {
  const handle = handler(settings, () => assert.fail(), ':memory:');
  await handle({edited_message:message});
  await handle({message:{...message,is_automatic_forward:false}});
  await handle({message:{...message,sender_chat:{id:-100456}}});
});
test('album across separate handlers', async () => {
  const dir = mkdtempSync(join(tmpdir(), 'bot-test-'));
  const path = join(dir, 'db');
  let count = 0;
  for (const message_id of [7,8]) {
    const handle = handler(settings, () => count++, path); await handle({message:{...message,message_id,media_group_id:'123'}}); handle.close();
  }
  assert.equal(count,1);
  process.on('exit', () => rmSync(dir,{recursive:true,force:true}));
});
test('retry after failure', async () => {
  let attempts = 0;
  const handle = handler(settings, () => { if (++attempts === 1) throw Error('offline'); }, ':memory:');
  await assert.rejects(handle({message}), /offline/);
  await handle({message});
  assert.equal(attempts, 2);
});

