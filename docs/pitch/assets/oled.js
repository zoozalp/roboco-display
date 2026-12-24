// Plays the view sprite sheets (shots/<view>.png, from make_sprites.py) on .px elements,
// in step with the renderer: <div class="px" data-view="cards" data-skip="3" data-on="1.2">
// data-skip: seconds into the view's clip to show when it appears; data-on: scene time it lights up
// (dark before, with a short flicker), or "s:.85" for 85% into the narration. The sheet layout comes from shots/sprites.json.
(() => {
  const S = {"columns":10,"fps":10,"views":{"cards":{"frames":270,"rows":27},"gauges":{"frames":150,"rows":15},"graphs":{"frames":150,"rows":15},"clock":{"frames":60,"rows":6},"face":{"frames":150,"rows":15},"hot":{"frames":100,"rows":10}}};
  const els = [...document.querySelectorAll('.px[data-view]')];
  for (const el of els) {
    const v = S.views[el.dataset.view];
    el.style.backgroundImage = `url(../shots/${el.dataset.view}.png)`;
    el.style.backgroundSize = `${S.columns * 100}% ${v.rows * 100}%`;
  }
  const cs = getComputedStyle(document.documentElement);
  const v = k => parseFloat(cs.getPropertyValue(k));
  const onTime = on => !on ? 0 : on.startsWith('s:') ? (v('--lead') || .6) + (v('--speech') || 4) * parseFloat(on.slice(2)) : parseFloat(on);
  stageOnSeek(t => {
    for (const el of els) {
      const v = S.views[el.dataset.view];
      // the clip starts when the layer appears: data-on, else its entrance delay (--d)
      const on = el.dataset.on ? onTime(el.dataset.on) : parseFloat(getComputedStyle(el).animationDelay) || 0;
      const local = t - on;
      // dark before data-on, then two quick flickers
      const lit = local >= 0 && !(local < .25 && local % .12 > .06);
      el.style.visibility = lit ? 'visible' : 'hidden';
      const n = Math.floor((Math.max(0, local) + parseFloat(el.dataset.skip || 0)) * S.fps) % v.frames;
      const col = n % S.columns, row = Math.floor(n / S.columns);
      el.style.backgroundPosition = `${col / (S.columns - 1) * 100}% ${v.rows > 1 ? row / (v.rows - 1) * 100 : 0}%`;
    }
  });
})();
