import { setTimeout as sleep } from 'node:timers/promises';
import { config, handler } from './bot.mjs';
import { healthServer } from './health.mjs';

const settings = config(process.env);
async function api(method, body = {}) {
  const response = await fetch('https://api.telegram.org/bot' + settings.token + '/' + method, {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(body), signal: AbortSignal.timeout(45000)
  });
  const data = await response.json();
  if (!data.ok) throw Object.assign(Error(method + ' — ' + data.description), {
    status: data.error_code, delay: data.parameters?.retry_after
  });
  return data.result;
}

const handle = handler(settings, body => api('sendMessage', body));
healthServer().listen(Number(process.env.PORT || 10000), '0.0.0.0');
let offset;
console.log('Запускаю бота для канала', settings.channel);
while (true) {
  try {
    const updates = await api('getUpdates', { offset, timeout: 30, allowed_updates: ['message'] });
    for (const update of updates) {
      try {
        await handle(update);
      } catch (error) {
        if (error.status !== 400 && error.status !== 403) throw error;
        console.error('Пропущено сообщение', update.message?.message_id, error.message);
      }
      offset = update.update_id + 1;
    }
  } catch (error) {
    console.error(error.message);
    if ([401, 404, 409].includes(error.status) || error.code === 'ERR_SQLITE_ERROR') process.exit(1);
    await sleep(1000 * (error.delay || 5));
  }
}
