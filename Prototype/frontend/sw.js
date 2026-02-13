// sw.js (Service Worker)
const CACHE_NAME = 'attendance-system-cache-v3';
const urlsToCache = [
  '/',
  '/index.html',
  '/login.html',
  '/student_dashboard.html',
  '/faculty_dashboard.html',
  '/mark_attendance_faculty_scan.html',
  '/mark_attendance_student_scan.html',
  '/manual_attendance.html',
  '/view_attendance_student.html',
  '/view_attendance_faculty.html',
  '/static/style.css',
  '/static/script.js',
  '/static/icons/icon-192x192.png',
  '/static/icons/icon-512x512.png'
];

self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then(cache => {
        console.log('Opened cache');
        return cache.addAll(urlsToCache);
      })
  );
});

self.addEventListener('fetch', event => {
  event.respondWith(
    fetch(event.request)
      .then(response => {
        // Cache the new response
        return caches.open(CACHE_NAME)
          .then(cache => {
            cache.put(event.request, response.clone());
            return response;
          });
      })
      .catch(() => {
        // Network request failed, try to get it from the cache
        return caches.match(event.request);
      })
  );
});

self.addEventListener('activate', event => {
  const cacheWhitelist = [CACHE_NAME];
  event.waitUntil(
    caches.keys().then(cacheNames => {
      return Promise.all(
        cacheNames.map(cacheName => {
          if (cacheWhitelist.indexOf(cacheName) === -1) {
            return caches.delete(cacheName);
          }
        })
      );
    })
  );
});