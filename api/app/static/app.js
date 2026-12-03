(function () {
  'use strict';
  var REFRESH_MS = 15000;
  var LABEL = { pothole: 'Pothole', speed_bump: 'Speed bump', manhole: 'Manhole', rough: 'Rough road', other: 'Other' };
  var LETTER = { pothole: 'P', speed_bump: 'S', manhole: 'M', rough: 'R', other: 'O' };
  var FEEDBACK = { false_alarm: 'False alarm', fixed: 'Fixed' };

  var $ = function (id) { return document.getElementById(id); };
  var noMap = typeof window.L === 'undefined';
  if (noMap) {
    // The map library comes from a public CDN. Without it the list must still work.
    document.getElementById('map').textContent = 'The map could not load. The list still works.';
    var chain = { addTo: function () { return chain; }, setView: function () { return chain; }, clearLayers: function () {}, addLayer: function () {}, on: function () {}, panTo: function () {}, fitBounds: function () {}, invalidateSize: function () {} };
    window.L = { map: function () { return chain; }, tileLayer: function () { return chain; }, layerGroup: function () { return chain; }, marker: function () { return chain; }, divIcon: function () { return {}; }, latLngBounds: function () { return {}; } };
  }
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
        'Score ' + p.confidence.toFixed(2) + ' (not a probability), ' + p.confirmations + ' drives, sort score ' + p.rank.toFixed(2)));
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
      summaryEl.textContent = s.potholes + ' candidate places (unverified), from ' + s.detections + ' detections in ' + s.drives + ' drives';
      render();
    }).catch(showError);
  }

  ['f-class', 'f-min', 'f-hide'].forEach(function (id) {
    $(id).addEventListener('change', function () { fitted = false; id === 'f-hide' ? render() : load(); });
  });
  load();
  setInterval(function () { if (!document.hidden) load(); }, REFRESH_MS);
})();
