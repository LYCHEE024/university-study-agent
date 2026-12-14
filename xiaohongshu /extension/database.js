let allPosts = [];

function loadPosts() {
  chrome.storage.local.get(['posts'], (res) => {
    allPosts = res.posts || [];
    render(allPosts);
  });
}

function render(posts) {
  const grid = document.getElementById('grid');
  const empty = document.getElementById('empty');
  document.getElementById('count').textContent = allPosts.length + ' 篇';

  if (!posts.length) {
    grid.innerHTML = '';
    empty.style.display = 'block';
    return;
  }
  empty.style.display = 'none';

  // Build cards without any inline event handlers
  grid.innerHTML = posts.map(p => {
    const cover = (p.imageData && p.imageData[0]) || (p.images && p.images[0]);
    const coverEl = cover
      ? `<img class="card-cover" data-src="${cover}">`
      : `<div class="card-cover-placeholder">📄</div>`;
    const tagHtml = (p.tags || []).slice(0, 4).map(t =>
      `<span class="tag">${t}</span>`
    ).join('');
    const date = p.savedAt ? new Date(p.savedAt).toLocaleDateString('zh-CN') : '';
    return `<div class="card" data-id="${p.id}">
        ${coverEl}
        <div class="card-body">
          <button class="card-del" data-id="${p.id}" title="删除">✕</button>
          <div class="card-title">${p.title || '（无标题）'}</div>
          <div class="card-stats">👍 ${p.likes||'-'}  🔖 ${p.collects||'-'}  💬 ${p.comments||'-'}</div>
          <div class="card-tags">${tagHtml}</div>
          <div class="card-date">${date}</div>
        </div>
      </div>`;
  }).join('');

  // Set img src and error handler programmatically
  grid.querySelectorAll('img.card-cover[data-src]').forEach(img => {
    img.src = img.dataset.src;
    img.addEventListener('error', () => { img.style.display = 'none'; });
  });

  // Card click → modal
  grid.querySelectorAll('.card').forEach(card => {
    card.addEventListener('click', (e) => {
      if (e.target.classList.contains('card-del')) return;
      const post = allPosts.find(p => p.id === card.dataset.id);
      if (post) openModal(post);
    });
  });

  // Delete
  grid.querySelectorAll('.card-del').forEach(btn => {
    btn.addEventListener('click', (e) => {
      e.stopPropagation();
      deletePost(btn.dataset.id);
    });
  });
}

function deletePost(id) {
  allPosts = allPosts.filter(p => p.id !== id);
  chrome.storage.local.set({ posts: allPosts }, () => render(filterPosts()));
}

function filterPosts() {
  const q = document.getElementById('search').value.toLowerCase().trim();
  if (!q) return allPosts;
  return allPosts.filter(p =>
    (p.title||'').toLowerCase().includes(q) ||
    (p.body||'').toLowerCase().includes(q) ||
    (p.tagLine||'').toLowerCase().includes(q)
  );
}

function openModal(post) {
  const mc = document.getElementById('modal-content');

  // Build modal HTML without inline handlers
  let html = `<h2>${post.title || '（无标题）'}</h2>
    <div class="modal-row"><div class="modal-label">正文</div>
      <div class="modal-val">${post.body || ''}</div></div>
    <div class="modal-row"><div class="modal-label">标签</div>
      <div class="modal-val">${post.tagLine || ''}</div></div>
    <div class="modal-row"><div class="modal-label">数据</div>
      <div class="modal-val">👍 ${post.likes||'-'}  🔖 ${post.collects||'-'}  💬 ${post.comments||'-'}</div></div>`;

  const displayImgs = (post.imageData || []).filter(Boolean).length
    ? post.imageData.filter(Boolean)
    : (post.images || []);
  if (displayImgs.length) {
    const imgTags = displayImgs.map((u, i) =>
      `<img class="modal-img" data-src="${u}" data-index="${i}">`
    ).join('');
    const label = post.imageData?.filter(Boolean).length ? '图片' : '图片（CDN链接，可能失效）';
    html += `<div class="modal-row"><div class="modal-label">${label}（${displayImgs.length}张）</div>
      <div class="modal-imgs">${imgTags}</div></div>`;
  }

  html += `<div class="modal-row"><div class="modal-label">来源</div>
    <div class="modal-val"><a href="${post.url}" target="_blank">${post.url||''}</a></div></div>
    <div class="modal-actions">
      <button class="btn-copy" id="mc-copy">复制全部文案</button>
      ${post.images?.length ? `<button class="btn-dl" id="mc-dl">⬇️ 下载全部图片</button>` : ''}
    </div>`;

  mc.innerHTML = html;

  // Set modal image srcs programmatically
  mc.querySelectorAll('img.modal-img[data-src]').forEach(img => {
    img.src = img.dataset.src;
    img.addEventListener('error', () => { img.style.display = 'none'; });
  });

  document.getElementById('modal-overlay').classList.add('open');

  document.getElementById('mc-copy').addEventListener('click', function() {
    const text =
      `【标题】\n${post.title}\n\n【正文】\n${post.body}\n\n` +
      `【标签】\n${post.tagLine}\n\n【数据】\n👍 ${post.likes}  🔖 ${post.collects}  💬 ${post.comments}\n\n【链接】\n${post.url}`;
    navigator.clipboard.writeText(text).then(() => {
      this.textContent = '✅ 已复制！';
      setTimeout(() => { this.textContent = '复制全部文案'; }, 2000);
    });
  });

  const dlBtn = document.getElementById('mc-dl');
  if (dlBtn) {
    dlBtn.addEventListener('click', function() {
      chrome.runtime.sendMessage({ action: 'downloadImages', urls: post.images, title: post.title });
      this.textContent = '✅ 已发送到下载文件夹';
    });
  }
}

document.getElementById('search').addEventListener('input', () => render(filterPosts()));

document.getElementById('modal-close').addEventListener('click', () => {
  document.getElementById('modal-overlay').classList.remove('open');
});
document.getElementById('modal-overlay').addEventListener('click', (e) => {
  if (e.target === document.getElementById('modal-overlay'))
    document.getElementById('modal-overlay').classList.remove('open');
});

document.getElementById('btn-export').addEventListener('click', function() {
  const btn = this;
  btn.textContent = '⏳ 导出中...';
  btn.disabled = true;
  chrome.runtime.sendMessage({ action: 'exportToLocal' }, (res) => {
    btn.disabled = false;
    if (res?.ok) {
      btn.textContent = `✅ 已导出 ${res.total} 篇`;
      setTimeout(() => { btn.textContent = '导出本地'; }, 3000);
    } else {
      btn.textContent = '❌ ' + (res?.error || '失败');
      setTimeout(() => { btn.textContent = '导出本地'; }, 4000);
    }
  });
});

document.getElementById('btn-reset-imgs').addEventListener('click', () => {
  if (!confirm('清除所有帖子的图片缓存（保留文字内容），需重新采集才能看到图片。确定？')) return;
  chrome.storage.local.get(['posts'], (res) => {
    // Only strip imageData (the stored base64 blobs). Keep images array (CDN URLs).
    const posts = (res.posts || []).map(p => {
      const { imageData, ...rest } = p;
      return rest;
    });
    chrome.storage.local.set({ posts }, () => {
      allPosts = posts;
      render(allPosts);
    });
  });
});

document.getElementById('btn-clear').addEventListener('click', () => {
  if (confirm('确定清空所有帖子吗？此操作不可撤销。')) {
    chrome.storage.local.set({ posts: [] }, () => {
      allPosts = [];
      render([]);
    });
  }
});

// ── Tabs ──────────────────────────────────────────────────
document.querySelectorAll('.tab').forEach(tab => {
  tab.addEventListener('click', () => {
    document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
    tab.classList.add('active');
    document.getElementById('tab-posts').style.display    = tab.dataset.tab === 'posts'    ? 'block' : 'none';
    document.getElementById('tab-generate').style.display = tab.dataset.tab === 'generate' ? 'block' : 'none';
    document.getElementById('tab-analyze').style.display  = tab.dataset.tab === 'analyze'  ? 'block' : 'none';
  });
});

// ── API key persistence (shared across tabs) ──────────────
chrome.storage.local.get(['apiKey'], res => {
  if (res.apiKey) {
    document.getElementById('api-key').value = res.apiKey;
    document.getElementById('analyze-api-key').value = res.apiKey;
  }
});
document.getElementById('api-key').addEventListener('change', function() {
  const k = this.value.trim();
  chrome.storage.local.set({ apiKey: k });
  document.getElementById('analyze-api-key').value = k;
});
document.getElementById('analyze-api-key').addEventListener('change', function() {
  const k = this.value.trim();
  chrome.storage.local.set({ apiKey: k });
  document.getElementById('api-key').value = k;
});

// ── Generate mimic posts ──────────────────────────────────
document.getElementById('btn-gen').addEventListener('click', function() {
  const apiKey   = document.getElementById('api-key').value.trim();
  const scenario = document.getElementById('scenario').value.trim();
  const status   = document.getElementById('gen-status');
  const results  = document.getElementById('gen-results');

  if (!apiKey) { status.textContent = '❌ 请先填写 Anthropic API Key'; return; }
  if (!allPosts.length) { status.textContent = '❌ 数据库还没有帖子，请先采集一些帖子'; return; }

  this.disabled = true;
  status.textContent = `⏳ 正在分析 ${allPosts.length} 篇帖子，生成仿写中…`;
  results.innerHTML = '';

  const sample = allPosts.slice(0, 12).map((p, i) =>
    `--- 参考帖${i+1} (👍${p.likes||'?'} 🔖${p.collects||'?'}) ---\n标题: ${p.title||''}\n正文: ${p.body||''}\n标签: ${p.tagLine||''}`
  ).join('\n\n');
  const genPrompt = `你是一个小红书运营专家。以下是真实爆款帖子，分析写作风格后，写5篇仿写帖子，自然推广 Magic Learning（AI把PPT课件转成双语学习笔记的工具，网址 magic-study.cn）。

规则：
- 口吻像真实留学生，不像广告，带口语化表达、情绪词
- Magic Learning 作为"顺手提到的工具"，不是主角
- 绝对不出现"推广""广告""链接"
- 每篇格式：【标题】【正文】【标签】
- 用 === 分隔每篇

场景偏好：${scenario || '英国/澳洲/美国留学生，期末/看不懂课件/找工具'}

参考帖子：
${sample}`;

  callDeepSeek(apiKey, genPrompt, 3000)
    .then(text => {
      this.disabled = false;
      status.textContent = '✅ 生成完成！点击每篇右上角可一键复制';
      const parts = text.split(/={2,}/).map(s => s.trim()).filter(Boolean);
      results.innerHTML = '';
      parts.forEach(post => {
        const div = document.createElement('div');
        div.className = 'generated-post';
        div.textContent = post;
        const btn = document.createElement('button');
        btn.className = 'copy-btn';
        btn.textContent = '复制';
        btn.addEventListener('click', () => {
          navigator.clipboard.writeText(post).then(() => {
            btn.textContent = '✅';
            setTimeout(() => { btn.textContent = '复制'; }, 2000);
          });
        });
        div.appendChild(btn);
        results.appendChild(div);
      });
    })
    .catch(e => {
      this.disabled = false;
      status.textContent = '❌ 生成失败：' + e.message;
    });
});

// ── DeepSeek direct call (extension page has host_permissions access) ────────

async function callDeepSeek(apiKey, prompt, maxTokens = 2000) {
  const resp = await fetch('https://api.deepseek.com/v1/chat/completions', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${apiKey}`
    },
    body: JSON.stringify({
      model: 'deepseek-chat',
      max_tokens: maxTokens,
      messages: [{ role: 'user', content: prompt }]
    })
  });
  if (!resp.ok) {
    const err = await resp.text().catch(() => resp.status);
    throw new Error(`API ${resp.status}: ${err}`);
  }
  const data = await resp.json();
  if (data.error) throw new Error(data.error.message || JSON.stringify(data.error));
  return data.choices[0].message.content;
}

// ── RAG helpers ───────────────────────────────────────────

function engagementScore(p) {
  const n = v => parseFloat((v || '0').toString().replace(/,/g, '').replace('万', '0000')) || 0;
  return n(p.likes) + 2 * n(p.collects) + n(p.comments);
}

// Keyword relevance retrieval (BM25-lite)
function retrieveRelevant(question, posts, topN = 12) {
  const kws = question.toLowerCase().split(/[\s，。？！、,\.!?]+/).filter(k => k.length > 1);
  const scored = posts.map(p => {
    const text = `${p.title||''} ${p.body||''} ${p.tagLine||''}`.toLowerCase();
    const kwHits = kws.reduce((sum, kw) => sum + (text.split(kw).length - 1), 0);
    return { post: p, score: kwHits * 10 + engagementScore(p) * 0.001 };
  });
  scored.sort((a, b) => b.score - a.score);
  const hasHits = scored.some(s => s.score >= 10);
  const pool = hasHits ? scored.filter(s => s.score >= 10) : scored;
  return pool.slice(0, topN).map(s => s.post);
}

function postsToContext(posts) {
  return posts.map((p, i) =>
    `--- 参考帖${i+1} (👍${p.likes||'?'} 🔖${p.collects||'?'} 综合分${Math.round(engagementScore(p))}) ---\n` +
    `标题: ${p.title||''}\n正文: ${(p.body||'').slice(0, 600)}\n标签: ${p.tagLine||''}`
  ).join('\n\n');
}

// ── Analyze tab ───────────────────────────────────────────

document.getElementById('btn-analyze').addEventListener('click', async function() {
  const apiKey  = document.getElementById('analyze-api-key').value.trim();
  const question = document.getElementById('analyze-q').value.trim();
  const status  = document.getElementById('analyze-status');
  const results = document.getElementById('analyze-results');

  if (!apiKey)   { status.textContent = '❌ 请先填写 Anthropic API Key'; return; }
  if (!question) { status.textContent = '❌ 请输入问题'; return; }
  if (!allPosts.length) { status.textContent = '❌ 数据库还没有帖子，请先采集'; return; }

  this.disabled = true;
  status.textContent = `⏳ 检索相关帖子并分析…`;
  results.innerHTML = '';

  const relevant = retrieveRelevant(question, allPosts);
  const context  = postsToContext(relevant);

  const prompt = `以下是从小红书数据库中检索到的相关爆款帖子（共${relevant.length}篇，按相关度排序）：

${context}

---

请根据以上帖子，深入分析并回答：${question}

要求：
- 提炼具体规律，不要泛泛而谈
- 给出可操作的结论
- 用中文回答`;

  try {
    const answer = await callDeepSeek(apiKey, prompt);
    this.disabled = false;
    status.textContent = `✅ 基于 ${relevant.length} 篇帖子分析完成`;

    const div = document.createElement('div');
    div.className = 'analyze-answer';
    div.textContent = answer;

    const sources = document.createElement('div');
    sources.className = 'analyze-sources';
    sources.innerHTML = '参考帖子：' + relevant.map(p =>
      `<span title="${p.url}">${(p.title||'无标题').slice(0,15)}</span>`
    ).join('');

    div.appendChild(sources);
    results.appendChild(div);
  } catch (e) {
    this.disabled = false;
    status.textContent = '❌ 分析失败：' + e.message;
  }
});

document.getElementById('btn-report').addEventListener('click', async function() {
  const apiKey = document.getElementById('analyze-api-key').value.trim();
  const status  = document.getElementById('analyze-status');
  const results = document.getElementById('analyze-results');

  if (!apiKey)  { status.textContent = '❌ 请先填写 Anthropic API Key'; return; }
  if (!allPosts.length) { status.textContent = '❌ 数据库还没有帖子，请先采集'; return; }

  this.disabled = true;
  status.textContent = `⏳ 分析全部 ${allPosts.length} 篇帖子，生成报告…`;
  results.innerHTML = '';

  const sorted = [...allPosts].sort((a, b) => engagementScore(b) - engagementScore(a));
  const top    = sorted.slice(0, 20);
  const context = postsToContext(top);

  const prompt = `你是一个小红书数据分析专家。以下是按互动量排序的真实爆款帖子（共${top.length}篇，从${allPosts.length}篇中筛出）：

${context}

请生成一份完整的爆款规律分析报告，包含：

1. **标题规律** — 高赞帖子标题的共同结构/句式/关键词
2. **开头钩子** — 正文第一句话的套路（痛点/悬念/共鸣/数字）
3. **内容结构** — 帖子的段落布局和信息组织方式
4. **高频情绪词** — 反复出现的词/情绪词列表
5. **标签策略** — 标签数量、类型、搭配规律
6. **可复用模板** — 2-3个可直接套用的写作公式

分析要具体、可操作，避免模糊建议。`;

  try {
    const answer = await callDeepSeek(apiKey, prompt, 3000);
    this.disabled = false;
    status.textContent = `✅ 报告生成完成（基于 ${top.length} 篇高互动帖子）`;

    const div = document.createElement('div');
    div.className = 'analyze-answer';
    div.textContent = answer;
    results.appendChild(div);
  } catch (e) {
    this.disabled = false;
    status.textContent = '❌ 生成失败：' + e.message;
  }
});

loadPosts();
