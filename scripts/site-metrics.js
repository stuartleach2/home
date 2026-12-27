// Disabled until the owner configures a GoatCounter site code.
(() => {
  const code = '';
  if (!/^[a-z0-9-]+$/.test(code) ||
      location.hostname !== 'www.stuartleachphotography.com' ||
      navigator.globalPrivacyControl || navigator.doNotTrack === '1') return;

  const script = document.createElement('script');
  script.async = true;
  script.dataset.goatcounter = 'https://' + code + '.goatcounter.com/count';
  script.src = 'https://gc.zgo.at/count.js';
  document.head.appendChild(script);
})();
