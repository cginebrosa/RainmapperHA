// Only inspect a bounded JPEG header. Never transmit the original or its EXIF.
export function metadata(buffer) {
  const view = new DataView(buffer);
  const out = {};
  try {
    if (view.getUint16(0) !== 0xffd8) return out;
    let offset = 2;
    while (offset + 10 <= buffer.byteLength) {
      const marker = view.getUint16(offset), size = view.getUint16(offset + 2);
      if (size < 2 || marker === 0xffda || marker === 0xffd9) return out;
      if (marker === 0xffe1 && view.getUint32(offset + 4) === 0x45786966) break;
      offset += size + 2;
    }
    const base = offset + 10;
    const little = view.getUint16(base) === 0x4949;
    const short = pos => view.getUint16(pos, little);
    const long = pos => view.getUint32(pos, little);
    if (short(base + 2) !== 42) return out;
    function directory(pointer) {
      const tags = {};
      if (!pointer) return tags;
      const start = base + long(pointer), count = Math.min(short(start), 256);
      for (let i = 0; i < count; i++) {
        const entry = start + 2 + i * 12;
        tags[short(entry)] = entry + 8;
      }
      return tags;
    }
    const root = directory(base + 4);
    const date = directory(root[0x8769])[0x9003] || root[0x132];
    if (date) {
      const day = String.fromCharCode(...new Uint8Array(buffer, base + long(date), 10)).replaceAll(':', '-');
      if (/^\d{4}-\d{2}-\d{2}$/.test(day) && new Date(day).toISOString().startsWith(day)) out.day = day;
    }
    const gps = directory(root[0x8825]);
    function degrees(tag, signs) {
      if (!gps[tag] || !gps[tag-1]) return NaN;
      const ref = String.fromCharCode(view.getUint8(gps[tag-1]));
      if (!signs.includes(ref) || short(gps[tag]-6) !== 5 || long(gps[tag]-4) !== 3) return NaN;
      const pos = base + long(gps[tag]);
      const value = i => long(pos+i) / long(pos+i+4);
      if (value(8) >= 60 || value(16) >= 60) return NaN;
      return (ref === signs[0] ? 1 : -1) * (value(0) + value(8)/60 + value(16)/3600);
    }
    const lat = degrees(2, 'NS'), lon = degrees(4, 'EW');
    if (Math.abs(lat) <= 90 && Math.abs(lon) <= 180) out.point = {lat, lon, source:'photo_exif', accuracy:null};
  } catch { /* Missing or truncated tags are optional. */ }
  return out;
}

export async function preparePhoto(file) {
  if (!file.size || file.size > 25 * 1024 * 1024) throw Error('Elige una foto de hasta 25 MB.');
  if (!/^image\/(jpeg|png|heic|heif|webp)$/i.test(file.type)) throw Error('Elige una foto en formato compatible, por ejemplo JPEG.');
  const info = metadata(await file.slice(0, 262144).arrayBuffer());
  const image = new Image();
  image.src = URL.createObjectURL(file);
  try {
    await image.decode();
    const scale = Math.min(1, 1600 / Math.max(image.naturalWidth, image.naturalHeight));
    const canvas = document.createElement('canvas');
    canvas.width = Math.max(1, Math.round(image.naturalWidth * scale));
    canvas.height = Math.max(1, Math.round(image.naturalHeight * scale));
    canvas.getContext('2d').drawImage(image, 0, 0, canvas.width, canvas.height);
    for (const quality of [.84, .64, .48]) {
      const photo = await new Promise(resolve => canvas.toBlob(resolve, 'image/jpeg', quality));
      if (photo && photo.size <= 1048576) return {...info, photo};
    }
    throw Error('La foto pesa demasiado. Elige otra o guarda sin foto.');
  } finally { URL.revokeObjectURL(image.src); }
}
