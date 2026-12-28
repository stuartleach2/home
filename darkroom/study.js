'use strict';
(() => {
  const get = id => document.getElementById(id);
  const photo = get('source'), edit = get('edit'), split = get('split');
  const ctx = edit.getContext('2d'), chart = get('hist').getContext('2d');
  if (!ctx || !chart) return;
  const controls = ['mono','brightness','contrast'].map(get);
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
  function render() {
    pending = false;
    if (!base) return;
    const [mono, brightness, contrast] = controls.map(input => {
      get(input.id + 'Out').value = input.value + '%';
      return input.valueAsNumber / 100;
    });
    const bins = new Uint32Array(256);
    const src = base.data, dst = result.data;
    const factor = 1 + contrast, offset = 255 * brightness - 128 * contrast;
    for (let i = 0; i < src.length; i += 4) {
      const grey = .2126*src[i] + .7152*src[i+1] + .0722*src[i+2];
      for (let c = i; c < i+3; c++) {
        dst[c] = (src[c] + mono * (grey - src[c])) * factor + offset;
      }
      dst[i+3] = 255;
      bins[Math.round(.2126*dst[i] + .7152*dst[i+1] + .0722*dst[i+2])]++;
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
    ctx.drawImage(photo, 0, 0, edit.width, edit.height);
    base = ctx.getImageData(0, 0, edit.width, edit.height);
    result = ctx.createImageData(edit.width, edit.height);
    render();
    edit.hidden = split.hidden = false;
    document.querySelector('.panel').hidden = document.querySelector('.legend').hidden = false;
    get('hint').textContent = 'Drag across the photograph to compare. Use the arrow keys for finer adjustments.';
    compare();
  }
  function frame(tall) {
    if (get('print').classList.contains('tall') === tall) return;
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
  get('portrait').onclick = () => frame(true);
  get('square').onclick = () => frame(false);
  split.oninput = compare;
  get('full').onclick = () => { split.value = split.value === '0' ? 50 : 0; compare(); };
  controls.forEach(input => {
    input.oninput = () => {
      if (split.value === '100') { split.value = 50; compare(); }
      if (!pending) { pending = true; requestAnimationFrame(render); }
    };
  });
  get('reset').onclick = () => {
    controls.forEach(input => { input.value = input.defaultValue; });
    split.value = 50;
    frame(false);
    compare();
    render();
  };
  if (photo.complete) ready();
})();
