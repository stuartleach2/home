'use strict';
(() => {
  const $ = id => document.getElementById(id);
  const photo = $('photo'), canvas = $('preview');
  const ctx = canvas.getContext('2d');
  if (!ctx) return;
  const W = canvas.width, H = canvas.height;
  const sliders = [$('aperture'), $('shutter'), $('iso')];
  const stops = ['2.8','4','5.6','8','11','16'];
  const times = ['1/1000','1/500','1/250','1/125','1/60','1/30','1/15','1/8','1/4','½','1'];
  const clamp = x => Math.max(0,Math.min(1,x));
  const noise = new Float32Array(W*H);
  const depth = new Float32Array(W*H);
  const water = new Float32Array(W*H);
  let base, buffer, field, manual = false, comparing = false, queued = false;
  let previous = '';
  function prepare() {
    if (base || !photo.naturalWidth) return;
    ctx.drawImage(photo,0,0,W,H);
    base = ctx.getImageData(0,0,W,H);
    buffer = ctx.createImageData(W,H);
    field = ctx.createImageData(W,H);
    let seed = 41;
    for (let p=0; p<W*H; p++) {
      seed = (Math.imul(seed,1664525)+1013904223) >>> 0;
      noise[p] = seed/2147483648-1;
      const x = p%W, y = Math.floor(p/W);
      // Hand-fitted to the ledge, pool and foreground of this particular frame.
      depth[p] = clamp((386-y)/85);
      const edge = Math.min(x-286,548-x,y-114,343-y);
      water[p] = clamp(edge/20)*clamp((base.data[p*4+2]-60)/120);
    }
    $('loading').hidden = true;
    document.querySelectorAll('#preview, .panel, .exercises, #challenge').forEach(el => el.hidden=false);
    update();
  }
  // Two separable box passes approximate defocus. Use the full image on iOS too.
  function blur(src,dst,r,vertical) {
    const length = vertical ? H : W, step = vertical ? W*4 : 4;
    for (let line=0; line<(vertical ? W : H); line++) {
      for (let c=0;c<3;c++) {
        const first = line*(vertical ? 4 : W*4)+c;
        let sum = src[first]*(r+1);
        for (let j=1;j<=r;j++) sum+=src[first+j*step];
        for (let j=0;j<length;j++) {
          dst[first+j*step] = sum/(2*r+1);
          sum+=src[first+Math.min(length-1,j+r+1)*step]-src[first+Math.max(0,j-r)*step];
        }
      }
    }
  }
  function scene(a,s) {
    if (previous === a+'/'+s) return;
    previous = a+'/'+s;
    const pixels = field.data;
    pixels.set(base.data);
    // Integrate a fixed spray pattern along the direction of travel.
    const trail = [1,2,3,5,8,13,21,34,55,89,144][s];
    for (let x=286;x<548;x++) {
      let sum = 0;
      for (let y=114-trail;y<343;y++) {
        const p=y*W+x;
        sum+=noise[p+W*40];
        if (y<114) continue;
        sum-=noise[p+W*(40-trail)];
        const detail = water[p]*sum*90/trail;
        for (let c=0;c<3;c++) pixels[p*4+c]+=detail;
      }
    }
    const radius = [10,6,3,1,0,0][a];
    if (!radius) return;
    const scratch = buffer.data;
    for (let pass=0;pass<2;pass++) {
      blur(pixels,scratch,radius,false);
      blur(scratch,pixels,radius,true);
    }
    for (let p=0;p<W*H;p++) {
      for (let c=p*4;c<p*4+3;c++) pixels[c]=base.data[c]+depth[p]*(pixels[c]-base.data[c]);
    }
  }
  function update() {
    queued=false;
    const [a,s,i] = sliders.map(el=>el.valueAsNumber);
    const values = ['f/'+stops[a],times[s]+' s',String(100*2**i)];
    sliders.forEach((el,k)=>{
      $('asi'[k]).value=values[k];
      el.setAttribute('aria-valuetext',values[k]);
    });
    const ev = 3-a+s-4+i-2;
    $('ev').textContent = comparing ? '' : (ev>0?'+':'')+ev+' EV';
    $('meter').style.setProperty('--position',100*clamp((ev+3)/6)+'%');
    $('meter').hidden = document.querySelector('.legend').hidden = comparing;
    $('reading').textContent = comparing ? 'Published photograph' : values[0]+' · '+values[1]+' · ISO '+values[2];
    $('study').setAttribute('aria-pressed',!manual);
    $('manual').setAttribute('aria-pressed',manual);
    $('mode').textContent = manual ? 'Brightness follows the meter. Each step doubles or halves the light or ISO setting.' :
      'Brightness stays steady so you can study one effect at a time. The meter shows what would happen in manual.';
    $('original').setAttribute('aria-pressed',comparing);
    $('original').textContent = comparing ? 'Back to simulation' : 'View photograph';
    photo.hidden=!comparing;
    canvas.hidden=comparing;
    $('advice').textContent = comparing ? 'This is the published photograph. Move any slider to return to the simulation.' :
      manual ? (ev===0 ? 'Balanced at zero. Compare the texture of the water and the detail under the trees.' :
        Math.abs(ev)+' stop'+(Math.abs(ev)===1?'':'s')+(ev>0?' above zero. Try a faster shutter, lower ISO or smaller opening.':' below zero. Try a slower shutter, higher ISO or wider opening.')) :
      (a<3?'The rock stays sharp as the trees soften. ':'Look at the leaves behind the falls. ')+
      (s<4?'Short exposures reveal spray. ':'Longer exposures smooth the water. ')+(i>=4?'Look for noise in the shade.':'');
    if (comparing) return;
    scene(a,s);
    const gain = manual ? 2**(ev/2.2) : 1;
    for (let p=0;p<W*H;p++) {
      const grain = noise[p]*2*2**(i/2);
      for(let c=p*4;c<p*4+3;c++) buffer.data[c]=field.data[c]*gain+grain;
      buffer.data[p*4+3]=255;
    }
    ctx.putImageData(buffer,0,0);
  }
  function shot(settings,m=false) {
    sliders.forEach((el,k)=>el.value=settings[k]);
    manual=m;
    comparing=false;
    update();
    $('study').focus({preventScroll:true});
    document.querySelector('.bench').scrollIntoView({block:'start'});
  }
  sliders.forEach(el=>el.oninput=()=>{
    comparing=false;
    if (!queued) requestAnimationFrame(update);
    queued=true;
  });
  $('manual').onclick=$('study').onclick=e=>{
    comparing=false;
    manual=e.currentTarget.id==='manual';
    update();
  };
  $('reset').onclick=()=>shot([3,4,2]);
  $('original').onclick=()=>{comparing=!comparing;update();};
  document.querySelectorAll('[data-shot]').forEach(btn=>btn.onclick=()=>shot(btn.dataset.shot.split(',')));
  $('challenge').onclick=()=>shot([3,2,2],true);
  photo.onload=prepare;
  if(photo.complete) prepare();
})();
