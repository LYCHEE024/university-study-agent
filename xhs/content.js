// content.js — collect current XHS post
(function () {

  function triggerLazyLoad() {
    return new Promise(resolve => {
      const max = Math.max(document.body.scrollHeight, 2000);
      let y = 0;
      const iv = setInterval(() => {
        window.scrollBy(0, 400);
        y += 400;
        if (y >= max) { clearInterval(iv); window.scrollTo(0, 0); setTimeout(resolve, 600); }
      }, 80);
      setTimeout(() => { clearInterval(iv); resolve(); }, 6000);
    });
  }

  function isPostImg(img) {
    const src = img.src || img.dataset.src || '';
    if (!src || src.startsWith('data:')) return false;
    if (!src.includes('sns-webpic') && !src.includes('ci.xiaohongshu.com')) return false;
    if (/avatar|profile|icon|head/i.test(src)) return false;
    const rect = img.getBoundingClientRect();
    const w = rect.width  || img.naturalWidth;
    const h = rect.height || img.naturalHeight;
    return w >= 60 && h >= 60;
  }

  async function collect() {
    await triggerLazyLoad();

    const url = location.href;
    const id  = url.match(/\/explore\/([a-f0-9]+)/)?.[1]
              || url.match(/\/discovery\/item\/([a-f0-9]+)/)?.[1]
              || String(Date.now());

    const qs = sel => document.querySelector(sel)?.innerText?.trim() || '';
    const qi = sel => parseInt((document.querySelector(sel)?.innerText || '0').replace(/\D/g,'')) || 0;

    const title   = qs('#detail-title, [class*="title"] h1, h1') || document.title;
    const content = qs('#detail-desc, [class*="note-content"] [class*="desc"], .desc');
    const author  = qs('[class*="author"] [class*="name"], .author-name, .nickname');
    const likes   = qi('[class*="like"] [class*="count"]');
    const collects= qi('[class*="collect"] [class*="count"]');
    const comments= qi('[class*="comment"] [class*="count"]');

    // Images: try carousel first, then all-page fallback
    const carouselSels = [
      '[class*="swiper-slide"] img','[class*="slide-item"] img',
      '[class*="note-slide"] img','[class*="image-slide"] img',
      '[class*="slides-content"] img','[class*="carousel"] img',
    ];
    let found = [];
    for (const s of carouselSels) {
      found = Array.from(document.querySelectorAll(s)).filter(isPostImg);
      if (found.length) break;
    }
    if (!found.length) found = Array.from(document.querySelectorAll('img')).filter(isPostImg);

    const seen = new Set();
    const images = found.reduce((acc, img) => {
      const src = img.src || img.dataset.src || '';
      const key = src.split('?')[0];
      if (!seen.has(key)) { seen.add(key); acc.push(src); }
      return acc;
    }, []);

    const tags = Array.from(document.querySelectorAll('[class*="tag"], a[href*="/search_result"]'))
      .map(el => el.innerText?.trim()).filter(t => t?.startsWith('#')).slice(0, 15);

    return { id, url, title, content, author, likes, collects, comments, images, tags, capturedAt: Date.now() };
  }

  collect().then(post => {
    chrome.runtime.sendMessage({ action: 'savePost', data: post }, res => {
      alert(res?.ok
        ? `✅ 采集成功！\n「${post.title.slice(0,25)}」\n图片 ${post.images.length} 张 · 共 ${res.total} 篇`
        : `❌ 失败: ${res?.error || '未知'}`);
    });
  }).catch(e => alert('❌ 出错: ' + e.message));

})();
