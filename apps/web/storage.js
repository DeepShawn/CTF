const memory = new Map();

export function readStored(key, fallback) {
  try {
    const raw = localStorage.getItem(key);
    if (raw !== null) return JSON.parse(raw);
  } catch (_) {}
  return memory.has(key) ? memory.get(key) : fallback;
}

export function writeStored(key, value) {
  memory.set(key, value);
  try { localStorage.setItem(key, JSON.stringify(value)); } catch (_) {}
}
