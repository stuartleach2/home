'use strict';
(() => {
  const get = id => document.getElementById(id);
  const photo = get('source'), edit = get('edit'), split = get('split');
  const ctx = edit.getContext('2d'), chart = get('hist').getContext('2d');
  if (!ctx || !chart) return;
  const controls = Array.from(document.querySelectorAll('.panel input[type=range]'));
  const square = {src: photo.getAttribute('src'), sizes: photo.sizes, srcset: photo.srcset};
  const portrait = {
    src: 'images/responsive/waterfalls-scale-haw-force-4-800.webp',
    sizes: '(max-width: 800px) 62vw, 435px',
    srcset: 'images/responsive/waterfalls-scale-haw-force-4-800.webp 800w, images/waterfalls/Scale%20Haw%20Force%204.jpg 1618w'
  };
  let base, result, pending = false;
  function compare() {
    const amount = split.valueAsNumber;
    get('print').style.setProperty('--split', amount + '%');
    get('line').hidden = amount === 0 || amount === 100;
    split.setAttribute('aria-valuetext', amount + '% published, ' + (100-amount) + '% edited');
    get('full').textContent = amount === 0 ? 'Compare' : 'Show full edit';
  }
  const presets = {
    neutral: {},
    dusk: {brightness:-5, contrast:12, highlights:-12, shadows:8, saturation:-18, blue:60, gold:35, vignette:20},
    north: {brightness:3, contrast:-8, temperature:-14, saturation:-38, shadows:10, blue:17},
    mono: {mono:100, contrast:29, highlights:-16, vignette:33, grain:15},
    wash: {brightness:6, contrast:-22, shadows:12, saturation:-23, temperature:7}
  };
  const tools = document.querySelectorAll('.tools button');
  function showTool(id) {
    tools.forEach(button => {
      const target = button.getAttribute('aria-controls');
      get(target).hidden = target !== id;
      button.setAttribute('aria-pressed', String(target === id));
    });
  }
  tools.forEach(button => button.onclick = () => showTool(button.getAttribute('aria-controls')));
  function preset(key) {
    for (const input of controls) {
      if (!input.closest('#framing')) input.value = presets[key][input.id] ?? 0;
    }
    get('preset').value = key;
    if (split.value === '100') { split.value = 50; compare(); }
    render();
  }
  get('preset').onchange = event => {
    const key = event.target.value;
    preset(key);
    showTool(key === 'dusk' ? 'tone' : ['mono','north','wash'].includes(key) ? 'colour' : 'light');
  };
  get('tryDusk').onclick = () => preset('dusk');

  // Crop the same part of the source for both the CSS preview and the pixel buffer.
  let cropKey = '';
  function crop(zoom, horizontal, vertical) {
    const key = [zoom,horizontal,vertical].join('/');
    if (cropKey === key) return;
    cropKey = key;
    const x = horizontal + .5, y = vertical + .5;
    photo.style.transformOrigin = (x*100) + '% ' + (y*100) + '%';
    photo.style.transform = 'scale(' + zoom + ')';
    get('horizontal').disabled = get('vertical').disabled = zoom === 1;
    // srcset can make naturalWidth differ from the decoded pixel width.
    // Draw the whole image with the same scale and origin as the published side.
    ctx.drawImage(photo, x * (1-zoom) * edit.width, y * (1-zoom) * edit.height,
                  zoom * edit.width, zoom * edit.height);
    base = ctx.getImageData(0, 0, edit.width, edit.height);
  }

  function render() {
    pending = false;
    if (!result || !photo.naturalWidth || !photo.complete) return;
    const values = {};
    controls.forEach(input => {
      get(input.id + 'Out').value = input.value + '%';
      values[input.id] = input.valueAsNumber / 100;
    });
    const {brightness, contrast, highlights, shadows, mono, temperature, saturation,
           blue, gold, balance, vignette, grain, zoom, horizontal, vertical} = values;
    crop(zoom, horizontal, vertical);
    const bins = new Uint32Array(256);
    const src = base.data, dst = result.data;
    const chroma = (1+saturation)*(1-mono);
    // A tone lookup table keeps all three channels in step and avoids tinting white.
    const tone = new Float32Array(256), tint = new Float32Array(256);
    for (let n=0; n<256; n++) {
      const l = n/255, edge = 4*l*(1-l);
      const warm = Math.min(1, Math.max(0, (l-.2)/.6 + balance*.8));
      tone[n] = (n-128)*contrast + brightness*255 +
        220*edge*(shadows*(1-l)**2 + highlights*l*l);
      tint[n] = (temperature*75 + 64*(gold*warm - blue*(1-warm))) * edge * (1-mono);
    }
    const w = edit.width, h = edit.height;
    let seed = 13;
    for (let y=0, i=0; y<h; y++) {
      const dy = (2*y/h-1)**2;
      for (let x=0; x<w; x++, i+=4) {
        const grey = .2126*src[i] + .7152*src[i+1] + .0722*src[i+2];
        const n = Math.round(grey);
        const radius = (2*x/w-1)**2 + dy;
        const shade = 1 - vignette*.22*radius*radius;
        // Repeatable noise avoids a flicker when moving another slider.
        seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
        const light = grey + tone[n] + grain*((seed>>>24)-127.5)*.32;
        const colour = tint[n];
        dst[i] = shade*(light + (src[i]-grey)*chroma + colour*.82);
        dst[i+1] = shade*(light + (src[i+1]-grey)*chroma + colour*.27);
        dst[i+2] = shade*(light + (src[i+2]-grey)*chroma - colour);
        dst[i+3] = 255;
        bins[Math.round(.2126*dst[i] + .7152*dst[i+1] + .0722*dst[i+2])]++;
      }
    }
    ctx.putImageData(result, 0, 0);
    chart.clearRect(0, 0, 512, 108);
    const max = Math.max(...bins);
    chart.fillStyle = '#d2baff';
    bins.forEach((count, i) => chart.fillRect(i*2, 108, 2, -104*Math.sqrt(count/max)));
  }
  function ready() {
    if (!photo.naturalWidth) return;
    edit.width = Math.min(1320, photo.naturalWidth);
    edit.height = Math.round(edit.width * photo.naturalHeight / photo.naturalWidth);
    cropKey = '';
    result = ctx.createImageData(edit.width, edit.height);
    render();
    edit.hidden = split.hidden = false;
    document.querySelector('.panel').hidden = document.querySelector('.legend').hidden = false;
    document.querySelector('.actions').hidden = false;
    get('hint').textContent = 'Drag across the photograph to compare. Use the arrow keys for finer adjustments.';
    compare();
  }
  function frame(tall) {
    if (!get('portrait') || get('print').classList.contains('tall') === tall) return;
    edit.hidden = get('line').hidden = true;
    get('print').classList.toggle('tall', tall);
    get('portrait').setAttribute('aria-pressed', String(tall));
    get('square').setAttribute('aria-pressed', String(!tall));
    Object.assign(photo, tall ? portrait : square);
  }
  photo.onload = ready;
  photo.onerror = () => {
    if (get('print').classList.contains('tall')) frame(false);
    else get('hint').textContent = 'The photograph could not load. Please reload the page.';
  };
  if (get('portrait') && get('square')) {
    get('portrait').onclick = () => frame(true);
    get('square').onclick = () => frame(false);
  }
  split.oninput = compare;
  get('full').onclick = () => { split.value = split.value === '0' ? 50 : 0; compare(); };
  controls.forEach(input => {
    input.oninput = () => {
      if (!input.closest('#framing')) get('preset').value = 'custom';
      if (split.value === '100') { split.value = 50; compare(); }
      if (!pending) { pending = true; requestAnimationFrame(render); }
    };
  });
  get('reset').onclick = () => {
    controls.forEach(input => { input.value = input.defaultValue; });
    split.value = 50;
    frame(false);
    get('preset').value = 'neutral';
    showTool('light');
    compare();
    render();
  };
  if (photo.complete) ready();
})();
