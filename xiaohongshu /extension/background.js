chrome.action.onClicked.addListener((tab) => {
  chrome.scripting.executeScript({
    target: { tabId: tab.id },
    files: ['content.js']
  });
});

// Convert blob to base64 data URL (works in service worker)
async function blobToBase64(blob) {
  const buf   = await blob.arrayBuffer();
  const bytes = new Uint8Array(buf);
  let binary  = '';
  for (let i = 0; i < bytes.length; i += 8192) {
    binary += String.fromCharCode(...bytes.subarray(i, i + 8192));
  }
  return `data:${blob.type || 'image/jpeg'};base64,${btoa(binary)}`;
}

const LOCAL_SERVER   = 'http://127.0.0.1:7788';
const DEEPSEEK_URL   = 'https://api.deepseek.com/v1/chat/completions';
const DEEPSEEK_MODEL = 'deepseek-chat';

async function callDeepSeek(apiKey, prompt, maxTokens = 3000) {
  const resp = await fetch(DEEPSEEK_URL, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${apiKey}`
    },
    body: JSON.stringify({
      model: DEEPSEEK_MODEL,
      max_tokens: maxTokens,
      messages: [{ role: 'user', content: prompt }]
    })
  });
  if (!resp.ok) {
    const errText = await resp.text().catch(() => resp.status);
    throw new Error(`DeepSeek HTTP ${resp.status}: ${errText}`);
  }
  const data = await resp.json();
  if (data.error) throw new Error(data.error.message || JSON.stringify(data.error));
  return data.choices[0].message.content;
}

async function syncToLocal(path, payload) {
  try {
    await fetch(`${LOCAL_SERVER}${path}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
  } catch (_) { /* server not running — silently skip */ }
}

chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {

  // ── Save post text immediately, then fetch images in background ──
  if (msg.action === 'savePost') {
    const post = msg.data;
    chrome.storage.local.get(['posts'], (res) => {
      const posts = res.posts || [];
      posts.unshift(post);
      chrome.storage.local.set({ posts }, () => {
        sendResponse({ ok: true, total: posts.length });

        // Mirror to local filesystem (strips imageData inside server)
        syncToLocal('/save', post);

        // Fetch images and update the saved post
        if (post.images && post.images.length) {
          (async () => {
            const imageData = [];
            for (const url of post.images) {
              try {
                const resp = await fetch(url, {
                  headers: { 'Referer': 'https://www.xiaohongshu.com/' }
                });
                if (resp.ok) {
                  const blob = await resp.blob();
                  imageData.push(await blobToBase64(blob));
                } else {
                  imageData.push(null);
                }
              } catch (e) {
                imageData.push(null);
              }
            }
            // Update the post entry with fetched image data
            chrome.storage.local.get(['posts'], (res2) => {
              const posts2 = res2.posts || [];
              const idx = posts2.findIndex(p => p.id === post.id);
              if (idx !== -1) {
                posts2[idx].imageData = imageData;
                chrome.storage.local.set({ posts: posts2 });
              }
            });
          })();
        }
      });
    });
    return true;
  }

  // ── Export all posts to local server ──────────────────────────
  if (msg.action === 'exportToLocal') {
    chrome.storage.local.get(['posts'], (res) => {
      const posts = res.posts || [];
      fetch(`${LOCAL_SERVER}/bulk`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(posts)
      })
        .then(r => r.json())
        .then(data => sendResponse({ ok: true, total: data.total }))
        .catch(() => sendResponse({ ok: false, error: '本地服务器未运行，请先执行: python server.py' }));
    });
    return true;
  }

  // ── Generate mimic posts via DeepSeek ────────────────────
  if (msg.action === 'generatePosts') {
    const { posts, apiKey, scenario } = msg;
    const sample = posts.slice(0, 12).map((p, i) =>
      `--- 参考帖${i+1} (👍${p.likes||'?'} 🔖${p.collects||'?'}) ---\n标题: ${p.title||''}\n正文: ${p.body||''}\n标签: ${p.tagLine||''}`
    ).join('\n\n');
    const prompt = `你是一个小红书运营专家。以下是真实爆款帖子，分析写作风格后，写5篇仿写帖子，自然推广 Magic Learning（AI把PPT课件转成双语学习笔记的工具，网址 magic-study.cn）。

规则：
- 口吻像真实留学生，不像广告，带口语化表达、情绪词
- Magic Learning 作为"顺手提到的工具"，不是主角
- 绝对不出现"推广""广告""链接"
- 每篇格式：【标题】【正文】【标签】
- 用 === 分隔每篇

场景偏好：${scenario || '英国/澳洲/美国留学生，期末/看不懂课件/找工具'}

参考帖子：
${sample}`;

    (async () => {
      try {
        const text = await callDeepSeek(apiKey, prompt, 3000);
        sendResponse({ ok: true, text });
      } catch (e) {
        sendResponse({ ok: false, error: String(e.message || e) });
      }
    })();
    return true;
  }

  // ── Generic AI call (used by analyze tab) ─────────────────
  if (msg.action === 'claudeRaw') {
    const { apiKey, prompt, maxTokens = 2000 } = msg;
    (async () => {
      try {
        const text = await callDeepSeek(apiKey, prompt, maxTokens);
        sendResponse({ ok: true, text });
      } catch (e) {
        sendResponse({ ok: false, error: String(e.message || e) });
      }
    })();
    return true;
  }

  // ── Open database page ──
  if (msg.action === 'openDatabase') {
    chrome.tabs.create({ url: chrome.runtime.getURL('database.html') });
    sendResponse({ ok: true });
    return true;
  }

});
