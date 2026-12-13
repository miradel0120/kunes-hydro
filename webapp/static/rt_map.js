/* 实时监控 · 地图版：行政图/卫星图切换，按状态或站类着色 */
const STREET = 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}';
const SAT = 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}';

const TC = { rain: '#00e5ff', flow: '#ff5470', flow_main: '#ffb020', flow_ctrl: '#e53935',
             level: '#ffb020', quality: '#38f0d0', met: '#b388ff' };
const TN = { rain: '雨量站', flow: '流量站', level: '水位站', quality: '水质站', met: '气象站' };
const SC = { online: '#38f0d0', offline: '#ffb020', alarm: '#ff5470' };

const SVG = {
  circle: c => `<svg width="18" height="18"><circle cx="9" cy="9" r="5.6" fill="${c}" stroke="#02101d" stroke-width="1.6"/></svg>`,
  triangle: c => `<svg width="18" height="18"><path d="M9 2.2 L15.6 14.6 L2.4 14.6 Z" fill="${c}" stroke="#02101d" stroke-width="1.4"/></svg>`,
  square: c => `<svg width="18" height="18"><rect x="3.4" y="3.4" width="11.2" height="11.2" fill="${c}" stroke="#02101d" stroke-width="1.4"/></svg>`,
  diamond: c => `<svg width="18" height="18"><path d="M9 2 L15.6 9 L9 16 L2.4 9 Z" fill="${c}" stroke="#02101d" stroke-width="1.4"/></svg>`,
  star: c => `<svg width="18" height="18"><path d="M9 1.8 L11.1 6.9 L16.6 7.3 L12.4 10.9 L13.7 16.3 L9 13.4 L4.3 16.3 L5.6 10.9 L1.4 7.3 L6.9 6.9 Z" fill="${c}" stroke="#02101d" stroke-width="1.2"/></svg>`
};

let map, baseLayer, markerLayer, overlayLayer, labelLayer, subsData, data = [], colorBy = 'status', bounds = null, SUB_STYLE = {}, showSub = true;

function shapeOf(s) {
  if (s.type === 'flow') return s.sub_type === '干流控制站' ? 'diamond' : 'triangle';
  if (s.type === 'level') return 'square';
  if (s.type === 'quality') return 'star';
  if (s.type === 'met') return 'diamond';
  return 'circle';
}

function colorOf(s) {
  if (colorBy === 'status') return s.alarm ? SC.alarm : (s.status === 'online' ? SC.online : SC.offline);
  if (s.type === 'flow') {
    if (s.sub_type === '干流控制站') return TC.flow_ctrl;
    if (s.sub_type === '干流站') return TC.flow_main;
    return TC.flow;
  }
  return TC[s.type] || '#fff';
}

async function init() {
  const [bm, st, basin, subs, streams, style, gaps] = await Promise.all([
    api('/api/map/bounds'), api('/api/stations'),
    fetch('/static/map/basin.geojson').then(r => r.json()),
    fetch('/static/map/subbasin.geojson').then(r => r.json()),
    fetch('/static/map/stream.geojson').then(r => r.json()),
    fetch('/static/map/subbasin_style.json').then(r => r.json()),
    fetch('/static/map/gapfill.geojson').then(r => r.json())
  ]);
  bounds = bm; SUB_STYLE = style; subsData = subs;
  const rt = await api('/api/realtime');
  const rmap = {};
  rt.forEach(r => { rmap[r.station] = r; });
  data = st.map(s => Object.assign({}, s, rmap[s.station] || {}));

  map = L.map('rtMap', { center: [(bm.north + bm.south) / 2, (bm.east + bm.west) / 2], zoom: 11, minZoom: 8, maxZoom: 18 });
  baseLayer = L.tileLayer(STREET, { maxZoom: 18, attribution: 'Esri World Street Map' }).addTo(map);

  // 子流域 / 河网 / 流域边界（配色与标注与 QGIS 工程一致）
  overlayLayer = L.layerGroup();
  L.geoJSON(gaps, {
    style: f => {
      const st = SUB_STYLE[String(f.properties.color_idx)] || SUB_STYLE['0'];
      return { stroke: false, fillColor: st.fill, fillOpacity: st.alpha };
    },
    interactive: false
  }).addTo(overlayLayer);
  L.geoJSON(subs, {
    style: f => {
      const st = SUB_STYLE[String(f.properties.color_idx)] || SUB_STYLE['0'];
      return { color: st.outline, weight: 1.1, fillColor: st.fill, fillOpacity: st.alpha };
    },
    onEachFeature: (f, lyr) => {
      const p = f.properties;
      if (!p.sub_id) return;
      const lbl = 'S' + String(p.sub_id).padStart(2, '0');
      lyr.bindTooltip(lbl + '　' + p.area + ' km²', { sticky: true });

    }
  }).addTo(overlayLayer);
  L.geoJSON(streams, {
    style: f => ({ color: f.properties.rank === 'main' ? '#7adcff' : '#5aa8d8',
                   weight: f.properties.rank === 'main' ? 2.4 : 1.2, opacity: .95 }),
    interactive: false
  }).addTo(overlayLayer);
  L.geoJSON(basin, { style: { color: '#00e5ff', weight: 2, fill: false }, interactive: false }).addTo(overlayLayer);
  overlayLayer.addTo(map);

  markerLayer = L.layerGroup().addTo(map);
  labelLayer = L.layerGroup().addTo(map);
  draw();

  document.getElementById('btn-street').onclick = () => switchBase('street');
  document.getElementById('btn-sat').onclick = () => switchBase('sat');
  document.getElementById('btn-status').onclick = () => { colorBy = 'status'; draw(); };
  document.getElementById('btn-type').onclick = () => { colorBy = 'type'; draw(); };
  document.getElementById('btn-sub').onclick = () => {
    showSub = !showSub;
    if (showSub) overlayLayer.addTo(map); else map.removeLayer(overlayLayer);
    document.getElementById('btn-sub').classList.toggle('active', showSub);
    if (showSub) labelLayer.addTo(map); else map.removeLayer(labelLayer);
  };
  document.getElementById('btn-fit').onclick = () => map.fitBounds([[bm.south, bm.west], [bm.north, bm.east]]);
  map.fitBounds([[bm.south, bm.west], [bm.north, bm.east]], { padding: [10, 10] });
  map.on('zoomend', () => {
    const el = document.getElementById('zoomLabel');
    if (el) el.textContent = 'z' + map.getZoom();
    refreshSubLabels();
  });
  refreshSubLabels();

  setInterval(refresh, 15000);
}

function refreshSubLabels() {
  if (!labelLayer || !subsData) return;
  labelLayer.clearLayers();
  const used = [];
  subsData.features.forEach(f => {
    const p = f.properties;
    if (!p.cx || !p.cy) return;
    const pt = map.latLngToContainerPoint([p.cy, p.cx]);
    if (used.some(u => Math.abs(u.x - pt.x) < 78 && Math.abs(u.y - pt.y) < 18)) return;
    used.push(pt);
    const lbl = 'S' + String(p.sub_id).padStart(2, '0');
    L.marker([p.cy, p.cx], { interactive: false, icon: L.divIcon({
      className: '', html: '<div class="sub-label">' + lbl + ' ' + p.area + ' km²</div>',
      iconSize: [90, 16], iconAnchor: [45, 8]
    }) }).addTo(labelLayer);
  });
}

function switchBase(kind) {
  map.removeLayer(baseLayer);
  baseLayer = L.tileLayer(kind === 'sat' ? SAT : STREET, {
    maxZoom: 18,
    attribution: kind === 'sat' ? 'Esri World Imagery' : 'Esri World Street Map'
  }).addTo(map);
  baseLayer.bringToBack();
  document.querySelectorAll('.base-btn').forEach(b => b.classList.remove('active'));
  const btn = document.getElementById(kind === 'sat' ? 'btn-sat' : 'btn-street');
  if (btn) btn.classList.add('active');
}

function draw() {
  markerLayer.clearLayers();
  let ok = 0, off = 0, al = 0;
  data.forEach(s => {
    const st = s.alarm ? 'alarm' : (s.status === 'online' ? 'online' : 'offline');
    if (st === 'alarm') al++; else if (st === 'online') ok++; else off++;
    const icon = L.divIcon({
      className: 'st-icon', html: SVG[shapeOf(s)](colorOf(s)),
      iconSize: [18, 18], iconAnchor: [9, 9], popupAnchor: [0, -10]
    });
    const m = L.marker([s.lat, s.lon], { icon });
    m.bindTooltip(`<b>${s.station}</b> ${s.name}<br>${s.sub_type || TN[s.type]} · ${st === 'alarm' ? '告警' : (st === 'online' ? '正常' : '离线')}`,
      { direction: 'top', offset: [0, -8] });
    m.on('click', () => showInfo(s));
    markerLayer.addLayer(m);
  });
  document.getElementById('c-ok').textContent = ok;
  document.getElementById('c-off').textContent = off;
  document.getElementById('c-alarm').textContent = al;
}

async function showInfo(s) {
  const d = await api('/api/station/' + encodeURIComponent(s.station));
  if (!d.ok) return;
  const vals = d.values.length
    ? d.values.map(v => `${v.element}：<b>${v.value}</b>（${v.ts}）`).join('<br>')
    : '暂无数据';
  document.getElementById('rt-info').innerHTML = `
    <div style="font-size:13px;color:#eaffff;margin-bottom:6px"><b>${d.station} ${d.name}</b></div>
    <div>${TN[d.type] || d.type}${d.sub_type ? ' / ' + d.sub_type : ''}　${d.subbasin || '-'}</div>
    <div>${d.lon !== null ? d.lon.toFixed(5) : '-'}°E, ${d.lat !== null ? d.lat.toFixed(5) : '-'}°N　${d.elev !== null ? d.elev + ' m' : ''}</div>
    <div>最近数据：${d.last_seen}</div>
    <div style="margin-top:8px;line-height:1.9">${vals}</div>`;
}

async function refresh() {
  const rt = await api('/api/realtime');
  const rmap = {};
  rt.forEach(r => { rmap[r.station] = r; });
  data = data.map(s => Object.assign({}, s, rmap[s.station] || {}));
  draw();
}

init();
