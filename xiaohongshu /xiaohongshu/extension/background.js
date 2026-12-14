// Inject content script when toolbar icon is clicked
chrome.action.onClicked.addListener((tab) => {
  chrome.scripting.executeScript({
    target: { tabId: tab.id },
    files: ['content.js']
  });
});

// Handle image download requests from content script
chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  if (msg.action === 'downloadImages') {
    const { urls, title } = msg;
    const safe = (title || 'xhs').replace(/[^\w\u4e00-\u9fa5]+/g, '_').slice(0, 40);
    urls.forEach((url, i) => {
      const ext = (url.match(/\.(webp|gif|png|jpg|jpeg)/i) || ['.jpg'])[0];
      chrome.downloads.download({
        url: url,
        filename: safe + '_' + (i + 1) + ext,
        conflictAction: 'uniquify'
      });
    });
    sendResponse({ ok: true, count: urls.length });
  }
  return true;
});
