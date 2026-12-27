// No conversation text, IDs, titles or URLs are sent to the native host.
(() => {
  let generation = null, baseline = null, timer = null, seenIdle = false;
  const selector = '[data-testid="stop-button"],button[aria-label="Stop generating"],button[aria-label="Stop streaming"]';
  const stop = () => document.querySelector(selector);
  const last = () => {
    const nodes = document.querySelectorAll('[data-message-author-role="assistant"]');
    return nodes[nodes.length - 1] || null;
  };
  const identity = node => node && (node.getAttribute("data-message-id") || node);
  document.addEventListener("click", e => {
    if (generation && e.target instanceof Element && e.target.closest(selector)) generation.cancelled = true;
  },true);
  function check() {
    if (stop()) {
      if (!generation && seenIdle) generation = {baseline, key:crypto.randomUUID(), path:location.pathname, cancelled:false};
      clearTimeout(timer); timer = null;
      return;
    }
    if (!generation) { baseline = identity(last()); seenIdle = true; return; }
    if (timer) return;
    timer = setTimeout(() => {
      timer = null;
      if (stop() || !generation) return;
      const message = last(), g = generation;
      generation = null;
      const id = identity(message);
      // Existing conversation navigation, a manual stop, or a missing new reply is not completion.
      const sameConversation = location.pathname === g.path || g.path === "/" && location.pathname.startsWith("/c/");
      if (!g.cancelled && sameConversation && message && id !== g.baseline && message.querySelector("p,pre,li,table")) {
        browser.runtime.sendMessage({type:"response-ended",key:g.key}).catch(()=>{});
      }
      baseline = id;
      seenIdle = true;
    },1500);
  }
  let queued = false;
  const observer = new MutationObserver(() => {
    if (queued) return;
    queued = true;
    setTimeout(() => { queued = false; check(); },200);
  });
  observer.observe(document.documentElement,{subtree:true,childList:true,attributes:true,attributeFilter:["data-testid","aria-label"]});
  check();
})();
