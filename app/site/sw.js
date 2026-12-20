/* Label Check service worker: lets the site install like an app and keep working offline for what you have already opened.
   Pages and scripts: network first (so you get updates), falling back to the saved copy. Data files: saved copy first, refreshed quietly. */
var VERSION = "lc-v1", SHELL = ["./", "index.html", "ask.html", "mine.html", "body.html", "check.html", "plan.html", "results.html", "coverage.html", "theme.css", "shell.js", "voice.js", "icons.js", "art.js", "search.js", "chat.js", "data/drugs.json", "data/plain.json", "data/cards_index.json", "icon-192.png", "icon-512.png", "manifest.webmanifest"];
self.addEventListener("install", function (e) { e.waitUntil(caches.open(VERSION).then(function (c) { return Promise.all(SHELL.map(function (u) { return c.add(u).catch(function () {}); })); }).then(function () { return self.skipWaiting(); })); });
self.addEventListener("activate", function (e) { e.waitUntil(caches.keys().then(function (ks) { return Promise.all(ks.filter(function (k) { return k !== VERSION; }).map(function (k) { return caches.delete(k); })); }).then(function () { return self.clients.claim(); })); });
self.addEventListener("fetch", function (e) {
  var r = e.request; if (r.method !== "GET") return; var u = new URL(r.url); if (u.origin !== location.origin) return;
  var isData = u.pathname.indexOf("/data/") >= 0;
  if (isData) {
    e.respondWith(caches.open(VERSION).then(function (c) { return c.match(r).then(function (hit) { var net = fetch(r).then(function (res) { if (res && res.ok) c.put(r, res.clone()); return res; }).catch(function () { return hit; }); return hit || net; }); }));
  } else {
    e.respondWith(fetch(r).then(function (res) { var copy = res.clone(); if (res.ok) caches.open(VERSION).then(function (c) { c.put(r, copy); }); return res; }).catch(function () { return caches.match(r).then(function (h) { return h || caches.match("index.html"); }); }));
  }
});
