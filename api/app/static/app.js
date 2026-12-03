(function () {
  'use strict';
  var REFRESH_MS = 15000;
  var LABEL = { pothole: 'Pothole', speed_bump: 'Speed bump', manhole: 'Manhole', rough: 'Rough road', other: 'Other' };
  var LETTER = { pothole: 'P', speed_bump: 'S', manhole: 'M', rough: 'R', other: 'O' };
  var FEEDBACK = { false_alarm: 'False alarm', fixed: 'Fixed' };

  var $ = function (id) { return document.getElementById(id); };
  var map = L.map('map').setView([33.89, 35.50], 13);
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19, attribution: '&copy; OpenStreetMap contributors'
  }).addTo(map);
  if (window.ResizeObserver) new ResizeObserver(function () { map.invalidateSize(); }).observe($('map'));
  var markerLayer = L.layerGroup().addTo(map);
  var markers = {};
  var selected = null;
  var data = [];
  var fitted = false;

  var listEl = $('list'), emptyEl = $('empty'), errorEl = $('error'), summaryEl = $('summary');

  function headers(extra) {
    var h = extra || {};
    try { var k = localStorage.getItem('roadsense_key'); if (k) h['X-API-Key'] = k; } catch (e) {}
    return h;
  }
  function api(path, opts) {
    opts = opts || {};
    opts.headers = headers(opts.headers);
    return fetch(path, opts).then(function (r) {
      if (r.status === 401) {
        var k = window.prompt('This server needs an API key');
        if (k) { try { localStorage.setItem('roadsense_key', k); } catch (e) {} }
        throw new Error('API key required');
      }
      if (!r.ok) throw new Error('Server answered ' + r.status);
      return r.json();
    });
  }
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined) e.textContent = text;
    return e;
  }
  function day(iso) { return iso ? iso.slice(0, 10) : ''; }
  function resolved(p) { return p.feedback === 'fixed' || p.feedback === 'false_alarm'; }

  function query() {
    var q = new URLSearchParams();
    var c = $('f-class').value;
    if (c) q.set('class', c);
    q.set('min_confirmations', String(Math.max(1, parseInt($('f-min').value, 10) || 1)));
    q.set('limit', '500');
    return q.toString();
  }

  function setFeedback(p, kind) {
    api('/feedback', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ pothole_id: p.id, kind: kind })
    }).then(load).catch(showError);
  }

  function select(id, pan) {
    selected = id;
    render();
    var p = data.find(function (x) { return x.id === id; });
    if (p && pan) map.panTo([p.lat, p.lon]);
    var row = listEl.querySelector('[data-id="' + id + '"]');
    if (row && !pan) row.scrollIntoView({ block: 'nearest' });
  }

  function pinIcon(p, sel) {
    var cls = 'pin' + (sel ? ' selected' : '') + (resolved(p) ? ' resolved' : '');
    var size = sel ? 34 : 28;
    return L.divIcon({
      className: '', iconSize: [size, size], iconAnchor: [size / 2, size / 2],
      html: '<div class="' + cls + '" aria-hidden="true">' + LETTER[p.class] + '</div>'
    });
  }

  function render() {
    var visible = data.filter(function (p) { return !($('f-hide').checked && resolved(p)); });
    listEl.textContent = '';
    markerLayer.clearLayers();
    markers = {};
    emptyEl.hidden = visible.length > 0;

    visible.forEach(function (p, i) {
      var sel = p.id === selected;
      var li = el('li', 'item' + (sel ? ' selected' : '') + (resolved(p) ? ' resolved' : ''));
      li.dataset.id = p.id;
      li.appendChild(el('span', 'pos', String(i + 1)));
      li.appendChild(el('span', 'glyph', LETTER[p.class]));
      var body = el('div');
      var t = el('div', 'title', LABEL[p.class]);
      if (p.feedback) t.appendChild(el('span', 'badge', FEEDBACK[p.feedback]));
      body.appendChild(t);
      body.appendChild(el('div', 'meta',
        'Confidence ' + Math.round(p.confidence * 100) + '%, ' + p.confirmations + ' drives, rank ' + p.rank.toFixed(2)));
      body.appendChild(el('div', 'meta', 'Seen ' + day(p.first_seen) + (p.last_seen !== p.first_seen ? ' to ' + day(p.last_seen) : '')));
      if (sel) {
        var act = el('div', 'actions');
        [['false_alarm', 'False alarm'], ['fixed', 'Fixed']].forEach(function (a) {
          var b = el('button', p.feedback === a[0] ? 'primary' : '', a[1]);
          b.type = 'button';
          b.setAttribute('aria-pressed', String(p.feedback === a[0]));
          b.addEventListener('click', function (e) { e.stopPropagation(); setFeedback(p, p.feedback === a[0] ? null : a[0]); });
          act.appendChild(b);
        });
        body.appendChild(act);
      }
      li.appendChild(body);
      li.addEventListener('click', function () { select(p.id, true); });
      listEl.appendChild(li);

      var m = L.marker([p.lat, p.lon], { icon: pinIcon(p, sel), keyboard: false, zIndexOffset: sel ? 1000 : 0 });
      m.on('click', function () { select(p.id, false); });
      markerLayer.addLayer(m);
      markers[p.id] = m;
    });

    if (!fitted && visible.length) {
      map.fitBounds(L.latLngBounds(visible.map(function (p) { return [p.lat, p.lon]; })), { padding: [30, 30] });
      fitted = true;
    }
  }

  function showError(e) {
    errorEl.textContent = 'Could not reach the server: ' + e.message;
    errorEl.hidden = false;
  }

  function load() {
    return Promise.all([api('/potholes?' + query()), api('/stats')]).then(function (r) {
      errorEl.hidden = true;
      data = r[0].potholes;
      var s = r[1];
      summaryEl.textContent = s.potholes + ' merged potholes from ' + s.detections + ' detections in ' + s.drives + ' drives';
      render();
    }).catch(showError);
  }

  // "Try a fresh case": send one place as two separate drives and compare what the server lists with what it should.
  var trial = null;      // { id, lat, lon, cls }
  var spot = null, spotMark = null;

  function metres(a, b) {
    var k = Math.PI / 180, x = (b.lon - a.lon) * k * Math.cos((a.lat + b.lat) / 2 * k), y = (b.lat - a.lat) * k;
    return Math.sqrt(x * x + y * y) * 6371000;
  }
  function listedNear(t) {
    return api('/potholes?min_confirmations=1&limit=5000&class=' + t.cls).then(function (r) {
      return r.potholes.filter(function (p) { return metres(p, t) < 20; });
    });
  }
  function describe(found) {
    if (!found.length) return 'no place listed';
    return found.length + (found.length === 1 ? ' place, ' : ' places, ') + found[0].confirmations + ' drives, confidence ' +
      Math.round(found[0].confidence * 100) + '%';
  }
  function verdict(cell, text, ok) {
    cell.textContent = (ok ? 'OK: ' : 'DIFFERENT: ') + text;
    cell.className = ok ? 'ok' : 'bad';
  }
  function send(t, drive) {
    return api('/detections', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ detections: [{ id: t.id + '-' + drive, drive_id: t.id + '-drive-' + drive, t_ms: Date.now(),
        lat: t.lat, lon: t.lon, class: t.cls, confidence: 0.8 }] })
    });
  }
  function newCase() {
    trial = null;
    $('t-1').disabled = false; $('t-2').disabled = true; $('t-class').disabled = false;
    ['t-o1', 't-o2'].forEach(function (id) { $(id).textContent = 'not sent yet'; $(id).className = ''; });
    $('t-msg').textContent = '';
  }
  map.on('click', function (e) {
    if (!$('try').open || trial) return;
    spot = { lat: e.latlng.lat, lon: e.latlng.wrap().lng };
    if (spotMark) map.removeLayer(spotMark);
    spotMark = L.circleMarker([spot.lat, spot.lon], { radius: 9 }).addTo(map);
    $('t-spot').textContent = 'Spot: ' + spot.lat.toFixed(5) + ', ' + spot.lon.toFixed(5);
  });
  $('t-1').addEventListener('click', function () {
    var c = map.getCenter();
    var where = spot || { lat: c.lat, lon: c.wrap().lng };
    var t = { id: 'try-' + Date.now().toString(36) + '-' + Math.floor(Math.random() * 1e6), lat: where.lat, lon: where.lon, cls: $('t-class').value };
    $('t-1').disabled = true;
    listedNear(t).then(function (before) {
      if (before.length) {
        $('t-1').disabled = false;
        $('t-msg').textContent = 'There is already a listed place here, so the expected result would not apply. Click an empty spot.';
        return;
      }
      trial = t; $('t-class').disabled = true; $('t-msg').textContent = '';
      return send(t, 1).then(function () { return listedNear(t); }).then(function (found) {
        verdict($('t-o1'), describe(found), found.length === 0);
        $('t-2').disabled = false;
        return load();
      });
    }).catch(function (e) { newCase(); showError(e); });
  });
  $('t-2').addEventListener('click', function () {
    var t = trial;
    $('t-2').disabled = true;
    send(t, 2).then(function () { return listedNear(t); }).then(function (found) {
      var ok = found.length === 1 && found[0].confirmations === 2 && Math.round(found[0].confidence * 100) === 96;
      verdict($('t-o2'), describe(found), ok);
      return load().then(function () { if (found.length) select(found[0].id, true); });
    }).catch(function (e) { $('t-2').disabled = false; showError(e); });
  });
  $('t-new').addEventListener('click', newCase);

  ['f-class', 'f-min', 'f-hide'].forEach(function (id) {
    $(id).addEventListener('change', function () { fitted = false; id === 'f-hide' ? render() : load(); });
  });
  load();
  setInterval(function () { if (!document.hidden) load(); }, REFRESH_MS);
})();
