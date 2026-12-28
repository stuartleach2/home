'use strict';
(() => {
  const byId = id => document.getElementById(id);
  const places = byId('places'), play = byId('play'), sky = byId('sky');
  const canvas = sky.querySelector('canvas');
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  const rad = Math.PI / 180;
  const stops = Array.from(document.querySelectorAll('#stories article'), (article, i) => {
    const name = article.querySelector('h2').textContent;
    places.add(new Option(String(i + 1).padStart(2, '0') + '  ·  ' + name, i));
    const pin = document.createElement('span');
    pin.className = 'pin';
    pin.dataset.name = name;
    byId('pins').append(pin);
    return {article, pin, lat: +article.dataset.lat * rad, lon: +article.dataset.lon * rad};
  });

  let index = 0, timer = null, globe;
  function pause() {
    clearTimeout(timer);
    timer = null;
    play.textContent = '▶ Play my journey';
  }
  function select(i, tour = false) {
    pause();
    index = (i + stops.length) % stops.length;
    places.value = index;
    stops.forEach(({article}, n) => { article.hidden = n !== index; });
    globe?.fly(stops[index]);
    if (tour) {
      play.textContent = 'Ⅱ Pause journey';
      timer = setTimeout(() => {
        if (index === stops.length - 1) pause();
        else select(index + 1, true);
      }, 8000);
    }
  }
  byId('controls').hidden = false;
  byId('prev').onclick = () => select(index - 1);
  byId('next').onclick = () => select(index + 1);
  places.onchange = () => select(+places.value);
  play.onclick = () => timer !== null ? pause() : select(index === stops.length - 1 ? 0 : index, true);
  byId('stories').addEventListener('focusin', pause);
  document.addEventListener('visibilitychange', () => { if (document.hidden) pause(); });
  motion.addEventListener('change', () => { pause(); globe?.overview(); });
  const place = new URLSearchParams(location.search).get('place');
  const initial = stops.findIndex(stop => stop.article.dataset.place === place);
  select(initial < 0 ? 0 : initial);

  // The articles and tour controls work independently of GPU support.
  const land = new Image();
  land.onload = () => {
    try {
      const gl = canvas.getContext('webgl', {alpha:true, antialias:false});
      if (!gl) return;
      globe = makeGlobe(gl);
      sky.hidden = false;
      document.body.classList.add('mapped');
      if (initial >= 0 || index !== 0 || timer !== null) globe.fly(stops[index]);
      else globe.overview();
    } catch (error) {
      console.warn('Globe unavailable', error);
      fallback();
    }
  };
  function fallback() {
    globe = null;
    sky.hidden = true;
    document.body.classList.remove('mapped');
  }
  canvas.addEventListener('webglcontextlost', fallback);
  land.src = 'atlas/land.webp';

  function makeGlobe(gl) {
    const program = gl.createProgram();
    function shader(type, source) {
      const s = gl.createShader(type);
      gl.shaderSource(s, source);
      gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(s));
      gl.attachShader(program, s);
    }
    shader(gl.VERTEX_SHADER, 'attribute vec2 p; varying vec2 uv; void main(){ uv=p; gl_Position=vec4(p,0.,1.); }');
    // Intersect orthographic rays with the unit sphere, then recover geographic coordinates.
    shader(gl.FRAGMENT_SHADER, `
      precision highp float;
      varying vec2 uv;
      uniform vec3 view;
      uniform sampler2D coast;
      const float PI=3.14159265;
      void main(){
        vec2 p=uv/view.z;
        float r=length(p);
        if(r>1.0){
          float glow=.42*exp(-18.0*(r-1.0));
          gl_FragColor=vec4(vec3(.45,.59,.94)*glow,glow);
          return;
        }
        float z=sqrt(max(0.,1.-r*r));
        float s=sin(view.y), c=cos(view.y);
        float lat=asin(clamp(z*s+p.y*c,-1.,1.));
        float lon=view.x+atan(p.x,z*c-p.y*s);
        vec2 st=vec2(fract(.5+lon/(2.*PI)),.5-lat/PI);
        float mask=texture2D(coast,st).r;
        vec3 n=vec3(p,z);
        float light=.42+.64*max(0.,dot(n,normalize(vec3(-.65,.58,.77))));
        vec3 sea=mix(vec3(.055,.10,.22),vec3(.13,.29,.41),z);
        vec3 ground=mix(vec3(.24,.52,.49),vec3(.79,.79,.65),smoothstep(.42,1.53,abs(lat)));
        vec3 color=mix(sea,ground,mask)*light;
        vec2 grid=abs(sin(vec2(lon,lat)*18.));
        color+=.06*(1.-smoothstep(.0,.022/view.z,min(grid.x,grid.y)));
        color+=vec3(.41,.56,.83)*pow(1.-z,3.);
        gl_FragColor=vec4(color,1.);
      }`);
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program));
    gl.useProgram(program);
    const attr = gl.getAttribLocation(program, 'p');
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1,-1, 3,-1, -1,3]), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(attr);
    gl.vertexAttribPointer(attr, 2, gl.FLOAT, false, 0, 0);
    gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, land);
    if (gl.getError() !== gl.NO_ERROR) throw Error('Map texture unavailable');
    gl.generateMipmap(gl.TEXTURE_2D);
    const view = gl.getUniformLocation(program, 'view');
    let lon = -.45, lat = .35, scale = .79, frame, drag;
    const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
    function draw() {
      if (sky.hidden) return;
      const size = Math.min(1400, Math.round(canvas.clientWidth * Math.min(devicePixelRatio, 2)));
      if (canvas.width !== size || canvas.height !== size) {
        canvas.width = canvas.height = size;
        gl.viewport(0, 0, size, size);
      }
      gl.uniform3f(view, lon, lat, scale);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
      const s = Math.sin(lat), c = Math.cos(lat);
      stops.forEach((stop, i) => {
        const x = Math.cos(stop.lat) * Math.sin(stop.lon - lon);
        const y = Math.sin(stop.lat), z = Math.cos(stop.lat) * Math.cos(stop.lon - lon);
        stop.x = (1 + scale * x) / 2;
        stop.y = (1 - scale * (y*c - z*s)) / 2;
        stop.pin.hidden = y*s + z*c <= 0;
        stop.pin.classList.toggle('active', i === index);
        stop.pin.style.left = stop.x * 100 + '%';
        stop.pin.style.top = stop.y * 100 + '%';
      });
    }
    function move(toLon, toLat, zoom, flight = false) {
      cancelAnimationFrame(frame);
      drag = null;
      const start = performance.now(), fromLon = lon, fromLat = lat, fromScale = scale;
      const delta = Math.atan2(Math.sin(toLon-lon), Math.cos(toLon-lon));
      function tick(now) {
        const t = motion.matches ? 1 : clamp((now-start)/(flight ? 2450 : 1050), 0, 1);
        const u = t*t*(3-2*t);
        lon = fromLon + delta*u;
        lat = fromLat + (toLat-fromLat)*u;
        scale = fromScale + (zoom-fromScale)*u;
        if (flight) scale -= (scale-.87)*Math.sin(Math.PI*u)**2;
        draw();
        if (t < 1) frame = requestAnimationFrame(tick);
      }
      tick(start);
    }
    const overview = () => move(12*rad, 46*rad, .8);
    const fly = stop => move(stop.lon, stop.lat, 3.7, true);
    const zoom = factor => { pause(); move(lon, lat, clamp(scale*factor, .8, 12)); };
    const buttons = byId('zoom').children;
    buttons[0].onclick = () => zoom(.55);
    buttons[1].onclick = () => { pause(); overview(); };
    buttons[2].onclick = () => zoom(1.8);
    canvas.onpointerdown = e => {
      if (!e.isPrimary) return;
      pause();
      cancelAnimationFrame(frame);
      canvas.setPointerCapture(e.pointerId);
      drag = {x:e.clientX, y:e.clientY, lon, lat, id:e.pointerId};
    };
    canvas.onpointermove = e => {
      if (!drag || drag.id !== e.pointerId) return;
      const dx = e.clientX-drag.x, dy = e.clientY-drag.y;
      if (Math.hypot(dx,dy) < 5 && !drag.moved) return;
      drag.moved = true;
      const k = 2/(canvas.clientWidth*scale);
      lon = drag.lon - dx*k/Math.max(.35,Math.cos(drag.lat));
      lat = clamp(drag.lat+dy*k,-Math.PI/2,Math.PI/2);
      draw();
    };
    canvas.onpointercancel = () => { drag = null; };
    canvas.onpointerup = e => {
      if (!drag || drag.id !== e.pointerId) return;
      const tap = !drag.moved;
      drag = null;
      if (!tap) return;
      const box = canvas.getBoundingClientRect();
      const distance = p => Math.hypot(p.x*box.width+box.left-e.clientX,p.y*box.height+box.top-e.clientY);
      const nearest = stops.filter(p => !p.pin.hidden && distance(p)<23).sort((a,b) => distance(a)-distance(b));
      if (nearest.length) select(stops.indexOf(nearest[0]));
    };
    new ResizeObserver(draw).observe(sky);
    return {overview, fly};
  }
})();
