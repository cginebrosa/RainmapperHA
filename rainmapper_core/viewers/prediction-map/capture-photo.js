// Copy only the JPEG EXIF segment into the scaled image, never the full file.
export const usableAltitude = value => Number.isFinite(value) && value >= -500 && value <= 9000;
export function metadata(buffer) {
  const view = new DataView(buffer);
  const out = {};
  try {
    if (view.getUint16(0) !== 0xffd8) return out;
    let offset = 2;
    while (true) {
      const marker = view.getUint16(offset), size = view.getUint16(offset + 2);
      if (size < 2 || marker === 0xffda || marker === 0xffd9 || offset + size + 2 > buffer.byteLength) return out;
      if (marker === 0xffe1 && size >= 16 && view.getUint32(offset + 4) === 0x45786966 &&
          view.getUint16(offset + 8) === 0) break;
      offset += size + 2;
    }
    // TIFF offsets must stay within the APP1 segment even on malformed input.
    const end = offset + 2 + view.getUint16(offset + 2);
    const base = offset + 10;
    const little = view.getUint16(base) === 0x4949;
    if (!little && view.getUint16(base) !== 0x4d4d) return out;
    const tiff = new DataView(buffer, 0, end);
    const short = pos => tiff.getUint16(pos, little);
    const long = pos => tiff.getUint32(pos, little);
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
    // The browser has already applied orientation to the canvas pixels.
    const orientation = root[0x112];
    if (orientation && short(orientation-6) === 3 && long(orientation-4) === 1) {
      tiff.setUint16(orientation, 1, little);
    }
    out.segment = new Uint8Array(buffer, offset, end-offset);
    const date = directory(root[0x8769])[0x9003] || root[0x132];
    if (date) {
      const start = base + long(date);
      if (start + 10 <= end) {
        const day = String.fromCharCode(...new Uint8Array(buffer, start, 10)).replaceAll(':', '-');
        if (/^\d{4}-\d{2}-\d{2}$/.test(day) && Number.isFinite(Date.parse(day)) &&
            new Date(day).toISOString().startsWith(day)) out.day = day;
      }
    }
    const gps = directory(root[0x8825]);
    function degrees(tag, signs) {
      if (!gps[tag] || !gps[tag-1]) return NaN;
      const ref = String.fromCharCode(tiff.getUint8(gps[tag-1]));
      if (!signs.includes(ref) || short(gps[tag]-6) !== 5 || long(gps[tag]-4) !== 3) return NaN;
      const pos = base + long(gps[tag]);
      const value = i => long(pos+i) / long(pos+i+4);
      if (value(8) >= 60 || value(16) >= 60) return NaN;
      return (ref === signs[0] ? 1 : -1) * (value(0) + value(8)/60 + value(16)/3600);
    }
    const lat = degrees(2, 'NS'), lon = degrees(4, 'EW');
    if (Math.abs(lat) <= 90 && Math.abs(lon) <= 180) out.point = {lat, lon, source:'photo_exif', accuracy:null};
    function rational(tag) {
      const entry = gps[tag];
      if (!entry || short(entry-6) !== 5 || long(entry-4) !== 1) return NaN;
      const pos = base + long(entry);
      return pos + 8 <= end ? long(pos) / long(pos+4) : NaN;
    }
    if (out.point) {
      // GPSHPositioningError is in metres. GPSDOP is dimensionless.
      const accuracy = rational(31);
      if (accuracy > 0 && accuracy <= 100000) out.point.accuracy = Math.max(.01, Math.round(accuracy * 100) / 100);
      // GPSAltitude is an unsigned rational. GPSAltitudeRef supplies the sign.
      if (gps[5] && (short(gps[5]-6) !== 1 || long(gps[5]-4) !== 1)) return out;
      const ref = gps[5] ? tiff.getUint8(gps[5]) : 0;
      const meters = (ref === 1 ? -1 : 1) * rational(6);
      if (ref <= 1 && usableAltitude(meters)) out.point.altitude = meters;
    }
  } catch { /* Missing or truncated tags are optional. */ }
  return out;
}

export async function preparePhoto(file) {
  if (!file.size || file.size > 25 * 1024 * 1024) throw Error('Elige una foto de hasta 25 MB.');
  if (!/^image\/(jpeg|png|heic|heif|webp)$/i.test(file.type)) throw Error('Elige una foto en formato compatible, por ejemplo JPEG.');
  const {segment, ...info} = metadata(await file.slice(0, 262144).arrayBuffer());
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
      const jpeg = await new Promise(resolve => canvas.toBlob(resolve, 'image/jpeg', quality));
      if (!jpeg || jpeg.size + (segment?.length || 0) > 1048576) continue;
      const photo = segment ? new Blob([jpeg.slice(0,2), segment, jpeg.slice(2)], {type:'image/jpeg'}) : jpeg;
      return {...info, photo, hasExif:!!segment};
    }
    throw Error('La foto pesa demasiado. Elige otra o guarda sin foto.');
  } finally { URL.revokeObjectURL(image.src); }
}
