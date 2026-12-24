// Stage runtime for pitch scenes.
// - Marks the body "portrait" when the frame is taller than wide.
// - Draws captions from window.__cues ([{start, end, text}], set by render.mjs).
// - window.__seek(t) is called by render.mjs for every frame; scenes may add their own
//   per-frame code with stageOnSeek(t => ...), e.g. a counter that counts up.
// - Opened in a normal browser, it plays in real time so you can preview the scene;
//   add ?t=3 to the URL to freeze it at 3 s.
(() => {
  const hooks = [];
  window.stageOnSeek = fn => hooks.push(fn);

  const setup = () => {
    if (innerHeight > innerWidth) document.body.classList.add('portrait');
    const cap = document.createElement('div');
    cap.className = 'captions';
    document.body.appendChild(cap);
    let shown = null;
    window.__seek = t => {
      const cue = (window.__cues || []).find(c => t >= c.start && t < c.end);
      const text = cue ? cue.text : null;
      if (text !== shown) { cap.textContent = text || ''; cap.classList.toggle('on', !!text); shown = text; }
      hooks.forEach(fn => fn(t));
    };

    if (window.__RENDER) return;
    const frozen = new URLSearchParams(location.search).get('t');
    if (frozen !== null) {
      for (const an of document.getAnimations()) { an.pause(); an.currentTime = +frozen * 1000; }
      window.__seek(+frozen);
      return;
    }
    const t0 = performance.now();
    const tick = () => { window.__seek((performance.now() - t0) / 1000); requestAnimationFrame(tick); };
    requestAnimationFrame(tick);
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', setup);
  else setup();

  // Counter helper: <span data-count="1200" data-from="0" style="--d:1s;--t:1.5s">
  stageOnSeek(t => {
    for (const el of document.querySelectorAll('[data-count]')) {
      const cs = getComputedStyle(el);
      const d = parseFloat(cs.getPropertyValue('--d')) || 0, len = parseFloat(cs.getPropertyValue('--t')) || 1.5;
      const p = Math.min(1, Math.max(0, (t - d) / len)), e = 1 - Math.pow(1 - p, 3);
      const from = +(el.dataset.from || 0), to = +el.dataset.count;
      el.textContent = (el.dataset.prefix || '') + Math.round(from + (to - from) * e).toLocaleString(el.dataset.locale || undefined) + (el.dataset.suffix || '');
    }
  });
})();
