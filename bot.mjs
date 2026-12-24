import { DatabaseSync } from 'node:sqlite';

export function config(env) {
  const required = key => {
    const value = env[key]?.trim();
    if (!value) throw Error('Заполните ' + key + ' в .env');
    return value;
  };
  const token = required('BOT_TOKEN');
  const channel = required('CHANNEL_ID');
  if (!/^\d+:[\w-]+$/.test(token)) throw Error('Проверьте BOT_TOKEN');
  if (!/^-100\d+$/.test(channel)) throw Error('Проверьте CHANNEL_ID');
  function button(text, key) {
    const url = required(key);
    if (!URL.canParse(url) || new URL(url).protocol !== 'https:') throw Error('Проверьте ' + key);
    return { text, url };
  }
  const site = button('Сайт', 'SITE_URL');
  const contacts = new URL(site.url);
  contacts.pathname = contacts.pathname.replace(/\/+$/, '') + '/contacts';
  contacts.search = '';
  contacts.hash = '';
  return { token, channel, text: required('MESSAGE_TEXT'), keyboard: [
    [site, button('ВКонтакте', 'VK_URL')],
    [button('Ютуб', 'YOUTUBE_URL'), { text: 'Контакты', url: contacts.href }]
  ] };
}

export function handler(settings, send, file = 'comments.sqlite') {
  const db = new DatabaseSync(file);
  db.exec('CREATE TABLE IF NOT EXISTS posts (id TEXT PRIMARY KEY)');
  const seen = db.prepare('SELECT 1 FROM posts WHERE id = ?');
  const save = db.prepare('INSERT INTO posts VALUES (?)');
  const handle = async ({message: m}) => {
    if (!m?.is_automatic_forward || String(m.sender_chat?.id) !== settings.channel) return;
    const key = [settings.channel, m.chat.id, m.media_group_id ? 'album-' + m.media_group_id : m.message_id].join('/');
    if (seen.get(key)) return;
    await send({
      chat_id: m.chat.id,
      text: settings.text,
      reply_parameters: { message_id: m.message_id, allow_sending_without_reply: false },
      reply_markup: { inline_keyboard: settings.keyboard }
    });
    save.run(key);
  };
  handle.close = () => db.close();
  return handle;
}

