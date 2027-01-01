import {language, t} from './capture-labels.js';
import {preparePhoto, usableAltitude} from './capture-photo.js';
import {openQueue, upload} from './capture-queue.js';

function read(key) {
  try { return JSON.parse(localStorage.getItem(key)); } catch { return null; }
}
export const account = () => read('rainmapperMaplibreAuth') || {};
const today = () => {
  const d = new Date();
  return new Date(d - d.getTimezoneOffset()*60000).toISOString().slice(0,10);
};
const coords = p => [p.lat, p.lon].map(n => n.toFixed(5)).join(', ') +
  (usableAltitude(p.altitude) ? t('altitude') + Math.round(p.altitude) + ' m' : '');
function button(label, click) {
  const b = document.createElement('button');
  b.type = 'button'; b.textContent = label; b.onclick = click;
  return b;
}

export function createCapture(auth, map, apiBase, onReceived = () => {}) {
  if (!document.getElementById('capture-style')) {
    const css = document.createElement('link');
    css.rel = 'stylesheet'; css.id = 'capture-style'; css.href = new URL('./capture.css', import.meta.url);
    document.head.append(css);
  }
  const storageOwner = auth.observationOwner ? auth.username + '/' + auth.observationOwner : auth.username;
  const key = 'rainmapper.field.' + storageOwner;
  const queue = openQueue(storageOwner);
  const recentKey = key + '.recent';
  let catalog = read(key), recent = read(recentKey) || [];
  let active = true, syncing = false, retry = false, gpsRequest = 0, imageRequest = 0;
  let devicePoint, point, photo, exif, dateSource, level, draft, saved, preview;
  let working = false, reusePoint = false;
  const launch = button(t('launch'), open);
  launch.id = 'capture-launch';
  const dialog = document.createElement('dialog');
  dialog.className = 'field-sheet';
  dialog.setAttribute('aria-labelledby','field-title');
  dialog.innerHTML = `
    <div class="field-head"><div><strong id="field-title" data-label="new"></strong><small id="field-user"></small></div>
      <button id="field-pending" hidden></button><button id="field-close" >×</button></div>
    <div id="field-edit">
      <label for="field-species" data-label="species"></label>
      <select id="field-species" required disabled></select>
      <small id="field-catalog" role="status"></small>
      <label data-label="abundance"></label><div id="field-levels"></div>
      <div id="field-photo" hidden>
        <input hidden type="file" id="field-camera" accept="image/*" capture="environment">
        <input hidden type="file" id="field-file" accept="image/*">
        <div class="field-line"><img id="field-preview"  hidden>
          <button id="field-take" data-label="take"></button><button id="field-choose" data-label="choose"></button>
          <button id="field-remove" hidden data-label="remove"></button></div>
        <small id="field-drop"></small>
        <small id="field-meta" role="status"></small>
        <small id="field-exif-info"></small>
      </div>
      <div class="field-line"><label for="field-day" data-label="date"></label><input id="field-day" type="date"></div>
      <button id="field-photo-day" hidden></button>
      <label data-label="location"></label>
      <div class="field-line"><button id="field-exif" hidden data-label="photo"></button>
        <button id="field-gps" data-label="gps"></button><button id="field-map" data-label="map"></button></div>
      <small id="field-point" role="status"></small>
      <small id="field-error" role="alert"></small>
      <button class="field-primary" id="field-save" data-label="save"></button>
    </div>
    <div id="field-done" hidden><strong id="field-result" role="status"></strong>
      <button id="field-another" class="field-primary" data-label="another"></button>
      <button id="field-finish" data-label="finish"></button></div>
    <div id="field-list" hidden><div id="field-rows"></div>
      <button id="field-sync" class="field-primary" data-label="sync"></button><button id="field-back" data-label="back"></button></div>
    <small id="field-notice" role="status"></small><small id="field-offline"></small>`;
  const el = name => dialog.querySelector('#field-' + name);
  const set = (name, value) => { el(name).textContent = value; };
  const mac = /Mac/.test(navigator.platform) && !navigator.maxTouchPoints;
  let lastLanguage;
  function refreshLanguage() {
    if (lastLanguage === language()) return;
    lastLanguage = language();
    try { localStorage.setItem('rainmapper.field.language',lastLanguage); } catch {}
    for (const node of dialog.querySelectorAll('[data-label]')) node.textContent = t(node.dataset.label);
    el('close').ariaLabel = t('close');
    el('preview').alt = t('attached');
    launch.ariaLabel = t('add');
    set('drop', mac ? t('dropMac') : t('drop'));
    renderCatalog();
    if (el('day').value) displayPoint();
    if (launch.isConnected) count().catch(storageError);
  }
  set('user', auth.name || auth.username);
  const main = document.querySelector('main');
  main.append(launch); document.body.append(dialog);
  const picker = document.createElement('div');
  picker.id = 'field-picker'; picker.hidden = true;
  main.append(picker);
  const current = () => {
    const user = account();
    return active && user.sessionToken === auth.sessionToken && user.username === auth.username && user.observationOwner === auth.observationOwner && user.deviceId === auth.deviceId;
  };
  function destroy() {
    active = false; gpsRequest++; imageRequest++;
    URL.revokeObjectURL(preview);
    dialog.close(); dialog.remove(); launch.remove(); picker.remove(); queue.close();
    window.removeEventListener('online', sync);
    window.removeEventListener('storage', checkAccount);
  }
  function checkAccount() { if (!current()) destroy(); }
  window.addEventListener('storage', checkAccount);
  window.addEventListener('online', sync);
  async function api(action, body, hasPhoto = false) {
    if (!current()) throw Error('401');
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 30000);
    try {
      const res = await fetch(apiBase + '/capture/' + action, {
        method:'POST', cache:'no-store', signal:controller.signal, body, redirect:'error',
        headers:{Authorization:'Bearer ' + auth.sessionToken, 'X-Rainmapper-Device':auth.deviceId,
          'X-Rainmapper-Photo':hasPhoto ? '1' : '0'}
      });
      if (!res.ok) throw Error(String(res.status));
      return await res.json();
    } finally { clearTimeout(timeout); }
  }
  function show(view) {
    for (const id of ['edit','done','list']) el(id).hidden = view !== id;
    set('title', view === 'edit' ? t('new') : view === 'list' ? t('device') : t('saved'));
    dialog.scrollTop = 0;
  }
  function open() {
    if (!current()) return;
    if (!saved && !el('day').value) reset();
    dialog.showModal();
  }
  function reset(keep = false, useGPS = true) {
    gpsRequest++; imageRequest++;
    reusePoint = keep;
    level = draft = saved = null;
    el('species').value = '';
    el('day').max = today();
    if (!keep) {
      devicePoint = point = null; dateSource = 'device'; el('day').value = today();
    }
    displayPhoto(null);
    set('notice','');
    show('edit'); renderCatalog(); set('error','');
    if (!keep && useGPS) locate();
    else displayPoint();
  }
  function renderCatalog() {
    const select = el('species');
    const selected = select.value;
    const available = !!catalog?.species.length;
    select.disabled = !available;
    el('save').disabled = working || !available;
    set('catalog', !catalog ? t('connect') :
      available ? '' : t('empty'));
    const placeholder = new Option(t('select'), '');
    placeholder.disabled = true;
    select.replaceChildren(placeholder);
    if (!catalog) return;
    const rank = id => recent.includes(id) ? recent.indexOf(id) : recent.length;
    const options = catalog.species.map(([id, scientific, common]) =>
      new Option(common ? common + ' · ' + scientific : scientific, id));
    options.sort((a,b) => rank(a.value) - rank(b.value) || a.text.localeCompare(b.text, language()));
    select.append(...options);
    select.value = selected;
    if (select.selectedIndex < 0) select.selectedIndex = 0;
    renderLevels();
    const canAttach = canAttachPhoto();
    el('photo').hidden = !canAttach && !photo;
    el('drop').hidden = !canAttach;
    el('take').hidden = el('choose').hidden = !canAttach;
  }
  function renderLevels() {
    el('levels').replaceChildren(...catalog.levels.map(([id,label]) => {
      const b = button(id === 'absent' ? t('absent') : (label[language()] || label.en || label), () => { level = id; renderLevels(); });
      b.dataset.level = id;
      b.setAttribute('aria-pressed', level === id);
      return b;
    }));
  }

  el('species').onchange = () => {
    if (el('species').value && el('error').textContent === t('required')) set('error','');
  };
  el('day').onchange = () => { dateSource = 'manual'; };
  el('day').max = today();
  el('photo-day').onclick = () => { el('day').value = exif.day; dateSource = 'photo_exif'; };
  function displayPoint(message) {
    const source = point?.source;
    for (const [name, type] of [['gps','device_gps'],['exif','photo_exif'],['map','manual_decimal']]) {
      el(name).setAttribute('aria-pressed', type === source);
    }
    el('map').hidden = !map;
    if (photo) set('meta', [exif.point ? t('fromPhoto') + coords(exif.point) : t('noGPS'),
      devicePoint && source !== 'device_gps' ? t('mobile') + coords(devicePoint) : ''].filter(Boolean).join(' / '));
    set('point', message || (point ? coords(point) + (point.accuracy == null ? '' : ' · ±' + point.accuracy.toLocaleString(language(), {maximumFractionDigits:2}) + ' m')
      : t('pick')));
    set('save', point ? t('save') : t('draft'));
  }
  function locate() {
    reusePoint = false;
    const seq = ++gpsRequest;
    const failed = () => {
      if (seq === gpsRequest) displayPoint(point ? t('keep') + coords(point) :
        t('gpsError') + (map ? t('mark') : '') + t('orDraft'));
    };
    if (!navigator.geolocation) return failed();
    displayPoint(t('search'));
    navigator.geolocation.getCurrentPosition(({coords:c}) => {
      if (seq !== gpsRequest) return;
      devicePoint = point = {lat:c.latitude,lon:c.longitude,accuracy:c.accuracy,source:'device_gps'};
      if (usableAltitude(c.altitude)) point.altitude = c.altitude;
      displayPoint();
    }, failed, {enableHighAccuracy:true,timeout:12000,maximumAge:15000});
  }
  el('gps').onclick = locate;
  el('exif').onclick = () => { gpsRequest++; reusePoint = false; point = exif.point; displayPoint(); };
  el('map').onclick = () => {
    gpsRequest++; dialog.close(); launch.hidden = true; picker.hidden = false;
    const done = () => { picker.hidden = true; launch.hidden = false; displayPoint(); open(); };
    picker.replaceChildren(button(t('cancel'), done),button(t('use'), () => {
      const {lat,lng} = map.getCenter().wrap();
      point = {lat,lon:lng,accuracy:null,source:'manual_decimal'}; done();
    }));
  };
  function displayPhoto(info) {
    URL.revokeObjectURL(preview); preview = null;
    exif = info; photo = info?.photo || null;
    set('exif-info', !photo ? '' : info.hasExif ? t('exif') :
      t('noExif'));
    el('remove').hidden = el('preview').hidden = !photo;
    el('exif').hidden = !info?.point;
    el('photo-day').hidden = !info?.day;
    if (photo) {
      preview = URL.createObjectURL(photo);
      el('preview').src = preview;
      set('photo-day',t('useDate') + info.day);
    }
    set('meta', !photo ? '' : info.point ? t('fromPhoto') + coords(info.point) : t('noGPS'));
  }
  function busy(value) {
    working = value;
    for (const id of ['take','choose','remove','pending','close','gps','map','exif']) el(id).disabled = value;
    el('save').disabled = working || el('species').disabled;
  }
  function canAttachPhoto() {
    return auth.canAttachObservationPhotos === true && catalog?.photos === true;
  }
  function acceptingPhoto() {
    return dialog.open && !el('edit').hidden && !working && canAttachPhoto() && current();
  }
  async function pick(file) {
    if (!file || !acceptingPhoto()) return;
    const seq = ++imageRequest;
    busy(true); set('error','');
    try {
      const info = await preparePhoto(file);
      if (seq !== imageRequest || !current() || !canAttachPhoto()) return;
      gpsRequest++;
      if (!reusePoint && point?.source !== 'manual_decimal') point = null;
      displayPhoto(info); displayPoint();
      if (!reusePoint && dateSource !== 'manual') {
        if (info.day) el('photo-day').click();
        else if (dateSource === 'photo_exif') { el('day').value = today(); dateSource = 'device'; }
      }
    } catch (e) { set('error', e.name === 'Error' ? e.message : t('read')); }
    finally { busy(false); }
  }
  el('camera').onchange = el('file').onchange = event => {
    const file = event.target.files[0];
    event.target.value = '';
    pick(file);
  };
  // Only process a file the user explicitly drops or pastes into this form.
  function receivePhoto(event) {
    const files = (event.clipboardData || event.dataTransfer)?.files;
    if (event.type === 'paste' && !files?.length) return;
    event.preventDefault();
    dialog.classList.remove('field-drag');
    if (!acceptingPhoto()) return;
    if (files?.length !== 1) {
      set('error', files?.length ? t('one') : t('missing'));
      return;
    }
    pick(files[0]);
  }
  dialog.ondragover = event => {
    event.preventDefault();
    const allowed = acceptingPhoto() && event.dataTransfer.types.includes('Files');
    event.dataTransfer.dropEffect = allowed ? 'copy' : 'none';
    dialog.classList.toggle('field-drag', allowed);
  };
  dialog.ondragleave = event => {
    if (!dialog.contains(event.relatedTarget)) dialog.classList.remove('field-drag');
  };
  dialog.ondrop = dialog.onpaste = receivePhoto;
  el('take').onclick = () => el('camera').click();
  el('choose').onclick = () => el('file').click();
  el('remove').onclick = () => { displayPhoto(null); displayPoint(); renderCatalog(); set('error',''); };
  function storageError() {
    set('notice',t('storage'));
  }
  async function count() {
    const keys = await queue.keys();
    el('pending').hidden = !keys.length;
    set('pending', t('pending') + keys.length);
    launch.textContent = t('launch') + (keys.length ? ' · ' + keys.length : '');
    if (!el('list').hidden) await list(keys);
    return keys;
  }
  async function list(keys) {
    const rows = document.createDocumentFragment();
    for (const id of keys) {
      const item = await queue.get(id);
      if (!item || !current()) continue;
      const {data} = item;
      const row = catalog?.species.find(s => s[0] === data.species);
      const label = (row?.[2] || row?.[1] || data.species) + ' · ' + data.day;
      if (data.source) {
        const text = document.createElement('p');
        text.textContent = label + t('queued');
        rows.append(text);
      } else {
        rows.append(button(label + t('complete'), () => {
          reset(false, false);
          draft = id; level = data.level; dateSource = data.dateSource; el('day').value = data.day;
          if (row) el('species').value = row[0];
          displayPhoto(item.photo && {...item.exif,photo:item.photo}); displayPoint(); renderCatalog();
        }));
      }
    }
    el('rows').replaceChildren(rows);
    if (!keys.length) set('rows',t('sent'));
  }
  async function sync() {
    if (!current() || !navigator.onLine) return;
    if (syncing) { retry = true; return; }
    let received = false;
    syncing = true;
    set('notice','');
    try {
      for (const id of await queue.keys()) {
        const item = await queue.get(id);
        if (!item?.data.source || !current()) continue;
        try {
          await upload(api, item);
        } catch (e) {
          const message = {
            '401':t('login'),
            '403':t('access'),
            '400':t('catalog'),
            '409':t('conflict')
          }[e.message];
          set('notice', (message || t('failed')) + t('retained'));
          if (!message || e.message === '401') break;
          continue;
        }
        await queue.remove(id);
        received = true;
        if (saved === id) set('result',t('received'));
      }
      await count();
    } catch { storageError(); }
    finally {
      syncing = false;
      if (received && current()) onReceived();
      if (retry) { retry = false; sync(); }
    }
  }
  el('save').onclick = async () => {
    if (working || !current()) return;
    set('notice','');
    const species = el('species').value;
    if (!species || !level) return set('error', !species ? t('required') : t('level'));
    if (!el('day').value || !el('day').validity.valid) return set('error',t('checkDate'));
    busy(true); gpsRequest++;
    const id = draft || Array.from(crypto.getRandomValues(new Uint8Array(16)), x => x.toString(16).padStart(2,'0')).join('');
    const data = {id, species, level, day:el('day').value, dateSource, photo:!!photo, ...point};
    try {
      await queue.put({data, photo, exif:photo && {point:exif.point,day:exif.day,hasExif:exif.hasExif}});
    } catch { busy(false); storageError(); return; }
    saved = id;
    recent = [species, ...recent.filter(value => value !== species)].slice(0,2);
    try { localStorage.setItem(recentKey,JSON.stringify(recent)); } catch {}
    set('result', point ? t('waiting') : t('incomplete'));
    el('another').hidden = !point;
    busy(false); show('done');
    try { await count(); } catch { storageError(); }
    sync();
  };
  el('another').onclick = () => reset(true);
  el('finish').onclick = () => el('close').click();
  el('close').onclick = () => {
    dialog.close();
    if (saved || !el('list').hidden) {
      saved = null; show('edit'); el('day').value = ''; displayPhoto(null);
    }
  };
  dialog.oncancel = e => { e.preventDefault(); el('close').click(); };
  el('pending').onclick = async () => {
    const hasChanges = !saved && (el('species').value || level || photo);
    if (hasChanges && el('list').hidden &&
        !confirm(t('discard'))) return;
    if (hasChanges) { reset(false, false); }
    show('list');
    try { await count(); } catch { storageError(); }
    set('notice',t('warning'));
  };
  el('back').onclick = () => { set('notice',''); show(saved ? 'done' : 'edit'); };
  el('sync').onclick = sync;
  async function prepare() {
    try {
      catalog = await api('catalog');
      if (!current()) return;
      renderCatalog();
      localStorage.setItem(key,JSON.stringify(catalog));
      if (!navigator.serviceWorker) throw Error();
      const registration = await navigator.serviceWorker.register(new URL('capture-worker.js',import.meta.url));
      const installing = registration.installing;
      const check = () => {
        if (installing.state === 'redundant' && !registration.active) set('offline',t('offlineError'));
      };
      installing?.addEventListener('statechange',check);
    } catch {
      if (!catalog || map) set('offline',t('offlineError'));
    }
  }
  refreshLanguage();
  if (map) prepare();
  sync();
  return {open,destroy,refreshLanguage};
}
