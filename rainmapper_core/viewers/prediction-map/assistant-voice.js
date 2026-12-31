// Neither speech recognition nor synthesis may silently switch to an online service.
export const locale = lang => ({es:'es-ES',ca:'ca-ES',en:'en-US'})[lang];

export function localVoice(lang) {
  return window.speechSynthesis?.getVoices?.().find(v =>
    v.localService === true && v.lang.split(/[-_]/)[0].toLowerCase() === lang);
}

export async function deviceRecognizer(lang) {
  const Speech = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!Speech?.available || !('processLocally' in Speech.prototype)) return null;
  try {
    const status = await Speech.available({langs:[locale(lang)], processLocally:true});
    return status === 'available' ? Speech : null;
  } catch {
    return null;
  }
}

// A fixed-size mono stream makes the local preview independent of Safari/Chrome
// container formats. No audio files on the server. All callbacks belong to one take.
const rate = 16000, seconds = 12, limit = seconds * rate;
export async function pcm16(blob) {
  const decoder = new OfflineAudioContext(1, 1, rate);
  const buffer = await decoder.decodeAudioData(await blob.arrayBuffer());
  const length = Math.min(buffer.length, limit);
  if (length < rate / 4) throw Error('short');
  const bytes = new DataView(new ArrayBuffer(length * 2));
  const mono = buffer.getChannelData(0);
  let peak = 0;
  for (let i=0; i<length; i++) {
    peak = Math.max(peak, Math.abs(mono[i]));
    bytes.setInt16(i*2, Math.round(Math.max(-1, Math.min(1, mono[i])) * 32767), true);
  }
  if (peak < .01) throw Error('silence');
  return bytes.buffer;
}

export function record({lang, mac, progress, done, failed}) {
  const controller = new AbortController();
  const {signal} = controller;
  let recorder, stream, recognition, timer, chunks = [], size = 0, finishing = false;
  function release() {
    clearTimeout(timer);
    stream?.getTracks().forEach(t => t.stop());
  }
  function cancel() {
    if (signal.aborted) return;
    controller.abort();
    release();
    chunks = [];
    if (recorder?.state === 'recording') recorder.stop();
    recognition?.abort();
  }
  function fail(reason) {
    if (signal.aborted) return;
    cancel();
    failed(reason);
  }
  function finish() {
    if (finishing || signal.aborted) return;
    finishing = true;
    progress('processing');
    if (recorder?.state === 'recording') recorder.stop();
    recognition?.stop();
    release();
    timer = setTimeout(() => fail('voiceError'), 15000);
  }
  function receive(text) {
    if (signal.aborted) return;
    if (!text?.trim() || text.length > 320) return fail('silence');
    cancel();
    done(text.trim());
  }
  async function send() {
    if (signal.aborted) return;
    release();
    timer = setTimeout(() => fail('voiceError'), 15000);
    try {
      const body = await pcm16(new Blob(chunks, {type:recorder.mimeType}));
      chunks = [];
      if (signal.aborted) return;
      const config = globalThis.RAINMAPPER_CONFIG?.predictionMap;
      const request = config?.assistantField === true ? authFetch : fetch;
      const response = await request(config?.assistantLive ? config.apiBase+'/assistant/transcribe' : '/assistant-preview/transcribe', {
        method:'POST', cache:'no-store', credentials:'omit', redirect:'error', signal,
        headers:{'Content-Type':'application/octet-stream','X-Assistant-Language':lang}, body,
      });
      if ([401,403].includes(response.status)) return fail('mapAccess');
      if (response.status === 503) return fail('offline');
      if (response.status === 429) return fail('busy');
      if (!response.ok) throw Error('unavailable');
      receive((await response.json()).text);
    } catch (error) {
      fail(['silence','short'].includes(error.message) ? 'silence' : 'voiceError');
    }
  }
  async function begin() {
    if (!window.isSecureContext) return fail('secure');
    if (mac) {
      // Only the configured same-origin field viewer can enable this path.
      const securePreview = location.protocol === 'https:' &&
        globalThis.RAINMAPPER_CONFIG?.predictionMap?.assistantField === true;
      if ((!securePreview && location.hostname !== '127.0.0.1') || !window.MediaRecorder ||
          !navigator.mediaDevices?.getUserMedia || !window.OfflineAudioContext) return fail('noMic');
      stream = await navigator.mediaDevices.getUserMedia({audio:{channelCount:1}, video:false});
      if (signal.aborted) return release();
      const mimeType = ['audio/webm;codecs=opus','audio/mp4','audio/ogg;codecs=opus']
        .find(type => MediaRecorder.isTypeSupported(type));
      recorder = new MediaRecorder(stream, mimeType ? {mimeType} : {});
      recorder.ondataavailable = ({data}) => {
        if (signal.aborted) return;
        size += data.size;
        if (size > 512 * 1024) return fail('voiceError');
        chunks.push(data);
      };
      recorder.onstop = send;
      recorder.onerror = () => fail('voiceError');
      stream.getAudioTracks()[0].onended = () => { if (!finishing) fail('voiceError'); };
      recorder.start(500);
    } else {
      const Speech = await deviceRecognizer(lang);
      if (signal.aborted) return;
      if (!Speech) return fail('noMic');
      recognition = new Speech();
      recognition.processLocally = true;
      if (recognition.processLocally !== true) return fail('noMic');
      recognition.lang = locale(lang);
      recognition.continuous = false;
      recognition.interimResults = false;
      recognition.onresult = e => receive(e.results[0]?.[0]?.transcript);
      recognition.onerror = e => fail(e.error === 'not-allowed' ? 'deniedMic' : 'voiceError');
      recognition.onend = () => fail('silence');
      recognition.start();
    }
    clearTimeout(timer);
    timer = setTimeout(finish, seconds * 1000);
    progress('listening');
  }
  timer = setTimeout(() => fail('voiceError'), 20000);
  Promise.resolve().then(begin).catch(error => fail(error.name === 'NotAllowedError' ? 'deniedMic' : 'voiceError'));
  return {cancel,finish};
}
