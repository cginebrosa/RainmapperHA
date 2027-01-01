import {preparePhoto} from './capture-photo.js';
import {openQueue, upload} from './capture-queue.js';

function read(key) {
  try { return JSON.parse(localStorage.getItem(key)); } catch { return null; }
}
export const account = () => read('rainmapperMaplibreAuth') || {};
const folded = text => text.trim().toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/^rovellon(es)?$/, 'rovello');
const today = () => {
  const d = new Date();
  return new Date(d - d.getTimezoneOffset()*60000).toISOString().slice(0,10);
};
const coords = p => [p.lat, p.lon].map(n => n.toFixed(5)).join(', ');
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
  const key = 'rainmapper.field.' + auth.username;
  const queue = openQueue(auth.username);
  const recentKey = key + '.recent';
  let catalog = read(key), recent = read(recentKey) || [];
  let active = true, syncing = false, retry = false, gpsRequest = 0, imageRequest = 0;
  let devicePoint, point, photo, exif, dateSource, species, level, draft, saved, preview;
  let working = false, reusePoint = false;
  const launch = button('+ Observación', open);
  launch.id = 'capture-launch';
  launch.setAttribute('aria-label', 'Añadir observación');
  const dialog = document.createElement('dialog');
  dialog.className = 'field-sheet';
  dialog.setAttribute('aria-labelledby','field-title');
  dialog.innerHTML = `
    <div class="field-head"><div><strong id="field-title">Nueva observación</strong><small id="field-user"></small></div>
      <button id="field-pending" hidden></button><button id="field-close" aria-label="Cerrar">×</button></div>
    <div id="field-edit">
      <label for="field-species">Especie</label>
      <input id="field-species" autocomplete="off" type="search" placeholder="Nombre común o científico">
      <div id="field-options"></div>
      <label>Abundancia</label><div id="field-levels"></div>
      <div id="field-photo" hidden>
        <input hidden type="file" id="field-camera" accept="image/*" capture="environment">
        <input hidden type="file" id="field-file" accept="image/*">
        <div class="field-line"><img id="field-preview" alt="Foto adjunta" hidden>
          <button id="field-take">Hacer foto</button><button id="field-choose">Elegir foto</button>
          <button id="field-remove" hidden>Quitar</button></div>
        <small id="field-meta"></small>
      </div>
      <div class="field-line"><label for="field-day">Fecha</label><input id="field-day" type="date"></div>
      <button id="field-photo-day" hidden></button>
      <label>Ubicación</label>
      <div class="field-line"><button id="field-exif" hidden>Foto</button>
        <button id="field-gps">GPS del móvil</button><button id="field-map">Marcar punto</button></div>
      <small id="field-point" role="status"></small>
      <small id="field-error" role="alert"></small>
      <button class="field-primary" id="field-save">Guardar</button>
    </div>
    <div id="field-done" hidden><strong id="field-result" role="status"></strong>
      <button id="field-another" class="field-primary">Añadir otra aquí</button>
      <button id="field-finish">Terminar</button></div>
    <div id="field-list" hidden><div id="field-rows"></div>
      <button id="field-sync" class="field-primary">Enviar pendientes</button><button id="field-back">Volver</button></div>
    <small id="field-notice" role="status"></small><small id="field-offline"></small>`;
  const el = name => dialog.querySelector('#field-' + name);
  const set = (name, value) => { el(name).textContent = value; };
  set('user', auth.name || auth.username);
  const main = document.querySelector('main');
  main.append(launch); document.body.append(dialog);
  const picker = document.createElement('div');
  picker.id = 'field-picker'; picker.hidden = true;
  main.append(picker);
  const current = () => {
    const user = account();
    return active && user.sessionToken === auth.sessionToken && user.username === auth.username && user.deviceId === auth.deviceId;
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
    set('title', view === 'edit' ? 'Nueva observación' : view === 'list' ? 'En este dispositivo' : 'Observación guardada');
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
    species = level = draft = saved = null;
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
  function selectSpecies(row) {
    species = row[0];
    el('species').value = row[2] || row[1];
    set('options', row[1]);
    el('species').blur();
  }
  function suggest() {
    const input = el('species');
    const query = folded(input.value);
    const matches = catalog.species.filter(row => row.slice(1).some(name => folded(name).includes(query)));
    const rank = row => recent.includes(row[0]) ? recent.indexOf(row[0]) : recent.length;
    matches.sort((a,b) => rank(a) - rank(b));
    const list = el('options');
    list.replaceChildren();
    for (const row of matches) {
      if (!query && document.activeElement !== input && !recent.includes(row[0])) continue;
      const label = row[2] ? row[2] + ' · ' + row[1] : row[1];
      list.append(button(label, () => selectSpecies(row)));
    }
    if (!matches.length) set('options','Prueba con otro nombre.');
    list.scrollTop = 0;
  }
  function renderCatalog() {
    el('save').disabled = working || !catalog;
    if (!catalog) { set('options','Abre la ficha con conexión para cargar las especies.'); return; }
    if (!species) suggest();
    el('levels').replaceChildren(...catalog.levels.map(([id,label]) => {
      const b = button(id === 'absent' ? 'Ausencia' : label, () => { level = id; renderCatalog(); });
      b.dataset.level = id;
      b.setAttribute('aria-pressed', level === id);
      return b;
    }));
    const canAttach = auth.canAttachObservationPhotos && catalog.photos;
    el('photo').hidden = !canAttach && !photo;
    el('take').hidden = el('choose').hidden = !canAttach;
  }
  el('species').oninput = () => { species = null; if (catalog) suggest(); };
  el('species').onfocus = () => { if (catalog) { el('species').select(); suggest(); } };
  el('day').onchange = () => { dateSource = 'manual'; };
  el('day').max = today();
  el('photo-day').onclick = () => { el('day').value = exif.day; dateSource = 'photo_exif'; };
  function displayPoint(message) {
    const source = point?.source;
    for (const [name, type] of [['gps','device_gps'],['exif','photo_exif'],['map','manual_decimal']]) {
      el(name).setAttribute('aria-pressed', type === source);
    }
    el('map').hidden = !map;
    if (photo) set('meta', [exif.point ? 'Foto · ' + coords(exif.point) : 'Foto sin GPS legible.',
      devicePoint && source !== 'device_gps' ? 'Móvil · ' + coords(devicePoint) : ''].filter(Boolean).join(' / '));
    set('point', message || (point ? coords(point) + (point.accuracy == null ? '' : ' · ±' + Math.round(point.accuracy) + ' m')
      : 'Elige una ubicación o guarda un borrador.'));
    set('save', point ? 'Guardar' : 'Guardar borrador');
  }
  function locate() {
    reusePoint = false;
    const seq = ++gpsRequest;
    const failed = () => {
      if (seq === gpsRequest) displayPoint(point ? 'GPS no disponible. Se conserva el punto ' + coords(point) :
        'Sin GPS. Usa una foto con ubicación' + (map ? ', marca el punto' : '') + ' o guarda un borrador.');
    };
    if (!navigator.geolocation) return failed();
    displayPoint('Buscando ubicación…');
    navigator.geolocation.getCurrentPosition(({coords:c}) => {
      if (seq !== gpsRequest) return;
      devicePoint = point = {lat:c.latitude,lon:c.longitude,accuracy:c.accuracy,source:'device_gps'};
      displayPoint();
    }, failed, {enableHighAccuracy:true,timeout:12000,maximumAge:15000});
  }
  el('gps').onclick = locate;
  el('exif').onclick = () => { gpsRequest++; reusePoint = false; point = exif.point; displayPoint(); };
  el('map').onclick = () => {
    gpsRequest++; dialog.close(); launch.hidden = true; picker.hidden = false;
    const done = () => { picker.hidden = true; launch.hidden = false; displayPoint(); open(); };
    picker.replaceChildren(button('Cancelar', done),button('Usar este punto', () => {
      const {lat,lng} = map.getCenter().wrap();
      point = {lat,lon:lng,accuracy:null,source:'manual_decimal'}; done();
    }));
  };
  function displayPhoto(info) {
    URL.revokeObjectURL(preview); preview = null;
    exif = info; photo = info?.photo || null;
    el('remove').hidden = el('preview').hidden = !photo;
    el('exif').hidden = !info?.point;
    el('photo-day').hidden = !info?.day;
    if (photo) {
      preview = URL.createObjectURL(photo);
      el('preview').src = preview;
      set('photo-day','Usar fecha de la foto · ' + info.day);
    }
    set('meta', !photo ? '' : info.point ? 'Foto · ' + coords(info.point) : 'Foto sin GPS legible.');
  }
  function busy(value) {
    working = value;
    for (const id of ['take','choose','remove','pending','close','gps','map','exif']) el(id).disabled = value;
    el('save').disabled = working || !catalog;
  }
  async function pick(event) {
    const file = event.target.files[0];
    if (!file) return;
    const seq = ++imageRequest;
    event.target.value = ''; busy(true); set('error','');
    try {
      const info = await preparePhoto(file);
      if (seq !== imageRequest) return;
      gpsRequest++;
      if (!reusePoint && point?.source !== 'manual_decimal') point = null;
      displayPhoto(info); displayPoint();
      if (!reusePoint && dateSource !== 'manual') {
        if (info.day) el('photo-day').click();
        else if (dateSource === 'photo_exif') { el('day').value = today(); dateSource = 'device'; }
      }
    } catch (e) { set('error', e.name === 'Error' ? e.message : 'No se pudo leer la foto. Prueba con JPEG.'); }
    finally { busy(false); }
  }
  el('camera').onchange = el('file').onchange = pick;
  el('take').onclick = () => el('camera').click();
  el('choose').onclick = () => el('file').click();
  el('remove').onclick = () => { displayPhoto(null); displayPoint(); renderCatalog(); set('error',''); };
  function storageError() {
    set('notice','No se ha podido guardar en este dispositivo. Revisa el espacio disponible o prueba sin foto.');
  }
  async function count() {
    const keys = await queue.keys();
    el('pending').hidden = !keys.length;
    set('pending', 'Pendientes · ' + keys.length);
    launch.textContent = '+ Observación' + (keys.length ? ' · ' + keys.length : '');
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
        text.textContent = label + ' · Pendiente de envío';
        rows.append(text);
      } else {
        rows.append(button(label + ' · Completar ubicación', () => {
          reset(false, false);
          draft = id; level = data.level; dateSource = data.dateSource; el('day').value = data.day;
          if (row) selectSpecies(row);
          displayPhoto(item.photo && {...item.exif,photo:item.photo}); displayPoint(); renderCatalog();
        }));
      }
    }
    el('rows').replaceChildren(rows);
    if (!keys.length) set('rows','Todo enviado.');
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
            '401':'Vuelve a iniciar sesión con esta cuenta.',
            '403':'Comprueba tus permisos para registrar y adjuntar fotos.',
            '400':'Revisa el catálogo de especies y abundancias.',
            '409':'Hay un conflicto con el registro. Consulta al administrador.'
          }[e.message];
          set('notice', (message || 'No se pudo enviar.') + ' Se conserva en este dispositivo.');
          if (!message || e.message === '401') break;
          continue;
        }
        await queue.remove(id);
        received = true;
        if (saved === id) set('result','Recibida en Rainmapper · Pendiente de validar');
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
    if (!species || !level) return set('error', !species ? 'Elige una especie de la lista.' : 'Indica la abundancia.');
    if (!el('day').value || !el('day').validity.valid) return set('error','Revisa la fecha.');
    busy(true); gpsRequest++;
    const id = draft || Array.from(crypto.getRandomValues(new Uint8Array(16)), x => x.toString(16).padStart(2,'0')).join('');
    const data = {id, species, level, day:el('day').value, dateSource, photo:!!photo, ...point};
    try {
      await queue.put({data, photo, exif:photo && {point:exif.point,day:exif.day}});
    } catch { busy(false); storageError(); return; }
    saved = id;
    recent = [species, ...recent.filter(value => value !== species)].slice(0,2);
    try { localStorage.setItem(recentKey,JSON.stringify(recent)); } catch {}
    set('result', point ? 'Guardada en este dispositivo · Pendiente de envío' : 'Borrador guardado · Falta la ubicación');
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
    if (!saved && (species || level || photo) && el('list').hidden &&
        !confirm('¿Dejar esta ficha sin guardar y abrir los pendientes?')) return;
    if (!saved && (species || level || photo)) { reset(false, false); }
    show('list');
    try { await count(); } catch { storageError(); }
    set('notice','Los pendientes se perderán si borras los datos del navegador.');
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
        if (installing.state === 'redundant' && !registration.active) set('offline','No se pudo preparar la ficha sin conexión.');
      };
      installing?.addEventListener('statechange',check);
    } catch {
      if (!catalog || map) set('offline','No se pudo preparar la ficha sin conexión.');
    }
  }
  if (map) prepare();
  count().then(sync).catch(storageError);
  return {open,destroy};
}
