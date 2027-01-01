// Store a single immutable envelope per capture. Read one attachment at a time.
export function openQueue(username) {
  const db = new Promise((resolve, reject) => {
    const req = indexedDB.open('rainmapper.field.' + username, 1);
    req.onupgradeneeded = () => req.result.createObjectStore('captures', {keyPath:'data.id'});
    req.onerror = () => reject(req.error);
    req.onsuccess = () => resolve(req.result);
  });
  async function transaction(mode, action) {
    const connection = await db;
    return new Promise((resolve, reject) => {
      const tx = connection.transaction('captures', mode);
      const req = action(tx.objectStore('captures'));
      tx.oncomplete = () => resolve(req.result);
      tx.onabort = () => reject(tx.error);
    });
  }
  return {
    keys: () => transaction('readonly', store => store.getAllKeys()),
    get: key => transaction('readonly', store => store.get(key)),
    put: async item => {
      const budget = await navigator.storage?.estimate?.().catch(() => null);
      if (budget && budget.quota - budget.usage < (item.photo?.size || 0) + 4096) throw Error('quota');
      return transaction('readwrite', store => store.put(item));
    },
    remove: key => transaction('readwrite', store => store.delete(key)),
    close: () => db.then(connection => connection.close()).catch(() => {}),
  };
}

export async function upload(api, item) {
  const {data, photo} = item;
  const header = JSON.stringify(data) + '\n';
  if (new TextEncoder().encode(header).length > 2049 || photo?.size > 1048576) throw Error('size');
  const body = new Blob(photo ? [header, photo] : [header], {type:'application/octet-stream'});
  const receipt = await api('save', body, !!photo);
  if (receipt.id !== data.id || receipt.photo !== !!photo || !receipt.observation) throw Error('receipt');
}
