// background.js
const SERVER = 'http://127.0.0.1:7788';

// Click icon → inject content script
chrome.action.onClicked.addListener(tab => {
  chrome.scripting.executeScript({ target: { tabId: tab.id }, files: ['content.js'] });
});

// Blob → base64 (service-worker safe)
async function toBase64(blob) {
  const bytes = new Uint8Array(await blob.arrayBuffer());
  let s = '';
  for (let i = 0; i < bytes.length; i += 8192)
    s += String.fromCharCode(...bytes.subarray(i, i + 8192));
  return `data:${blob.type || 'image/jpeg'};base64,${btoa(s)}`;
}

async function post(path, body) {
  try { await fetch(SERVER + path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }); } catch {}
}

chrome.runtime.onMessage.addListener((msg, _, respond) => {

  if (msg.action === 'savePost') {
    (async () => {
      try {
        const { posts = [] } = await chrome.storage.local.get(['posts']);
        const idx = posts.findIndex(p => p.id === msg.data.id);
        if (idx !== -1) posts.splice(idx, 1);
        posts.unshift(msg.data);
        await chrome.storage.local.set({ posts });
        respond({ ok: true, total: posts.length });
        post('/save', msg.data);

        // Fetch images as base64 in background
        if (msg.data.images?.length) {
          const imageData = await Promise.all(msg.data.images.map(async url => {
            try {
              const r = await fetch(url, { headers: { Referer: 'https://www.xiaohongshu.com/' } });
              return r.ok ? await toBase64(await r.blob()) : null;
            } catch { return null; }
          }));
          const { posts: p2 = [] } = await chrome.storage.local.get(['posts']);
          const i2 = p2.findIndex(p => p.id === msg.data.id);
          if (i2 !== -1) { p2[i2].imageData = imageData; await chrome.storage.local.set({ posts: p2 }); }
        }
      } catch (e) { respond({ ok: false, error: e.message }); }
    })();
    return true;
  }

  if (msg.action === 'exportToLocal') {
    (async () => {
      try {
        const { posts = [] } = await chrome.storage.local.get(['posts']);
        const r = await fetch(SERVER + '/bulk', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(posts) });
        const d = await r.json();
        respond({ ok: true, total: d.total });
      } catch { respond({ ok: false, error: '本地服务器未运行，请先执行: python server.py' }); }
    })();
    return true;
  }

  if (msg.action === 'openDatabase') {
    chrome.tabs.create({ url: chrome.runtime.getURL('database.html') });
    respond({ ok: true });
  }
});
