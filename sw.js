// 新版从 HTML 读取运行时。让已有访问者退出旧版缓存。
self.addEventListener('install', (event) => event.waitUntil(self.skipWaiting()));
self.addEventListener('activate', (event) => event.waitUntil((async () => {
  try {
    const keys = await caches.keys();
    await Promise.all(keys.filter((key) => key.startsWith('ctfkit-')).map((key) => caches.delete(key)));
  } finally {
    await self.registration.unregister();
  }
})()));
