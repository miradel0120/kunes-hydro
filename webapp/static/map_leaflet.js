/* 流域一张图（Leaflet）：在线卫星 / 本地影像 / 地形晕渲，可无限缩放 */
const TYPE_COLOR = { rain: '#00e5ff', flow: '#ff5470', level: '#ffb020', quality: '#38f0d0', met: '#b388ff' };
const TYPE_NAME = { rain: '雨量站', flow: '流量站', level: '水位站', quality: '水质站', met: '气象站' };
const STATUS_COLOR = { online: '#38f0d0', offline: '#ffb020', alarm: '#ff5470' };

const ESRI_SAT = 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}';
const SHAPE_SVG = {
  circle: (c) => `<svg width="16" height="16"><circle cx="8" cy="8" r="5.2" fill="${c}" stroke="#02101d" stroke-width="1.6"/></svg>`,
  triangle: (c) => `<svg width="16" height="16"><path d="M8 2 L14.2 13 L1.8 13 Z" fill="${c}" stroke="#02101d" stroke-width="1.4"/></svg>`,
  square: (c) => `<svg width="16" height="16"><rect x="3" y="3" width="10" height="10" fill="${c}" stroke="#02101d" stroke-width="1.4"/></svg>`,
  star: (c) => `<svg width="16" height="16"><path d="M8 1.6 L9.9 6.2 L14.8 6.6 L11.1 9.8 L12.2 14.6 L8 12 L3.8 14.6 L4.9 9.8 L1.2 6.6 L6.1 6.2 Z" fill="${c}" stroke="#02101d" stroke-width="1.2"/></svg>`,
  diamond: (c) => `<svg width="16" height="16"><path d="M8 1.8 L14 8 L8 14.2 L2 8 Z" fill="${c}" stroke="#02101d" stroke-width="1.4"/></svg>`
};
const SHAPE_KEY = { rain: 'circle', flow: 'triangle', level: 'square', quality: 'star', met: 'diamond' };

let map, layers = {}, stations = [], colorBy = 'type', markerLayer = null, SUB_STYLE = {}, labelLayer = null, subsData = null;

async function initLeaflet() {
  const [bounds, basin, subs, streams, st, style, gaps] = await Promise.all([
    api('/api/map/bounds'),
    fetch('/static/map/basin.geojson').then(r => r.json()),
    fetch('/static/map/subbasin.geojson').then(r => r.json()),
    fetch('/static/map/stream.geojson').then(r => r.json()),
    api('/api/stations'),
    fetch('/static/map/subbasin_style.json').then(r => r.json()),
    fetch('/static/map/gapfill.geojson').then(r => r.json())
  ]);
  SUB_STYLE = style;
  subsData = subs;
  stations = st;

  const sw = [bounds.south, bounds.west], ne = [bounds.north, bounds.east];

  map = L.map('leafletMap', {
    center: [(bounds.north + bounds.south) / 2, (bounds.east + bounds.west) / 2],
    zoom: 11, minZoom: 8, maxZoom: 18, zoomControl: true, preferCanvas: false
  });

  // 底图
  layers.sat = L.tileLayer(ESRI_SAT, {
    maxZoom: 18, maxNativeZoom: 18,
    attribution: 'Esri World Imagery'
  });
  layers.local = L.imageOverlay('/static/map/basin_clip.webp', [sw, ne], { opacity: 1 });
  layers.dem = L.imageOverlay('/static/map/hillshade_clip.webp', [sw, ne], { opacity: 0.9 });
  layers.sat.addTo(map);

  // 填缝：子流域面之间的空隙（QGIS 工程里的“子流域填缝”图层）
  L.geoJSON(gaps, {
    style: (f) => {
      const st = SUB_STYLE[String(f.properties.color_idx)] || SUB_STYLE['0'];
      return { stroke: false, fillColor: st.fill, fillOpacity: st.alpha };
    },
    interactive: false
  }).addTo(map);

  // 子流域：配色与标注位置取自 QGIS 工程（color_idx → 4 组色，cx/cy 为标注锚点）
  L.geoJSON(subs, {
    style: (f) => {
      const st = SUB_STYLE[String(f.properties.color_idx)] || SUB_STYLE['0'];
      return { color: st.outline, weight: 1.2, fillColor: st.fill, fillOpacity: st.alpha };
    },
    onEachFeature: (f, lyr) => {
      const p = f.properties;
      if (!p.sub_id) return;
      const lbl = 'S' + String(p.sub_id).padStart(2, '0');
      lyr.bindTooltip(lbl + '　' + p.area + ' km²', { sticky: true });

    }
  }).addTo(map);

  // 河网
  L.geoJSON(streams, {
    style: f => ({
      color: f.properties.rank === 'main' ? '#7adcff' : '#5aa8d8',
      weight: f.properties.rank === 'main' ? 2.6 : 1.4, opacity: 0.95
    }),
    interactive: false
  }).addTo(map);

  // 流域边界
  L.geoJSON(basin, { style: { color: '#00e5ff', weight: 2.4, fill: false }, interactive: false }).addTo(map);

  // 站点
  markerLayer = L.layerGroup().addTo(map);
  labelLayer = L.layerGroup().addTo(map);
  drawMarkers();

  map.fitBounds([[bounds.south, bounds.west], [bounds.north, bounds.east]], { padding: [8, 8] });

  // 工具条
  document.getElementById('btn-sat').onclick = () => switchBase('sat');
  document.getElementById('btn-local').onclick = () => switchBase('local');
  document.getElementById('btn-dem').onclick = () => switchBase('dem');
  document.getElementById('btn-fit').onclick = () => map.fitBounds([[bounds.south, bounds.west], [bounds.north, bounds.east]]);
  document.getElementById('btn-type').onclick = () => { colorBy = 'type'; drawMarkers(); setLegend('type'); };
  document.getElementById('btn-status').onclick = () => { colorBy = 'status'; drawMarkers(); setLegend('status'); };

  map.on('zoomend', () => {
    const el = document.getElementById('zoomLabel');
    if (el) el.textContent = 'z' + map.getZoom();
    refreshSubLabels();
  });
  refreshSubLabels();

  const params = new URLSearchParams(location.search);
  const b0 = params.get('base');
  if (b0 === 'local' || b0 === 'dem') switchBase(b0);

  document.getElementById('mg-sub').textContent = subs.features.length;
  document.getElementById('mg-st').textContent = stations.length;
  api('/api/broker/status').then(s => {
    const el = document.getElementById('mg-rows');
    if (el) el.innerHTML = s.today_rows + '<span class="unit">条</span>';
  });
}

function refreshSubLabels() {
  if (!labelLayer || !subsData) return;
  labelLayer.clearLayers();
  const used = [];
  subsData.features.forEach(f => {
    const p = f.properties;
    if (!p.cx || !p.cy) return;
    const pt = map.latLngToContainerPoint([p.cy, p.cx]);
    if (used.some(u => Math.abs(u.x - pt.x) < 78 && Math.abs(u.y - pt.y) < 18)) return;  // 防重叠
    used.push(pt);
    const lbl = 'S' + String(p.sub_id).padStart(2, '0');
    L.marker([p.cy, p.cx], { interactive: false, icon: L.divIcon({
      className: '', html: '<div class="sub-label">' + lbl + ' ' + p.area + ' km²</div>',
      iconSize: [90, 16], iconAnchor: [45, 8]
    }) }).addTo(labelLayer);
  });
}

function switchBase(kind) {
  // 在线卫星常驻底层，本地影像/晕渲作为叠加层（已按流域裁剪，不出现矩形边框）
  [layers.local, layers.dem].forEach(l => { if (l && map.hasLayer(l)) map.removeLayer(l); });
  if (kind === 'local') layers.local.addTo(map);
  if (kind === 'dem') layers.dem.addTo(map);
  document.querySelectorAll('.base-btn').forEach(b => b.classList.remove('active'));
  const btn = document.getElementById('btn-' + kind);
  if (btn) btn.classList.add('active');
}

function drawMarkers() {
  markerLayer.clearLayers();
  stations.forEach(s => {
    if (s.lon === null) return;
    let color = TYPE_COLOR[s.type];
    if (colorBy === 'status') {
      color = s.alarm ? STATUS_COLOR.alarm : (s.status === 'online' ? STATUS_COLOR.online : STATUS_COLOR.offline);
    }
    const shape = SHAPE_KEY[s.type] || 'circle';
    const icon = L.divIcon({
      className: 'st-icon',
      html: SHAPE_SVG[shape](color),
      iconSize: [16, 16], iconAnchor: [8, 8], popupAnchor: [0, -10]
    });
    const m = L.marker([s.lat, s.lon], { icon });
    const state = s.alarm ? '告警' : (s.status === 'online' ? '正常' : '离线');
    m.bindTooltip(`<b style="color:${TYPE_COLOR[s.type]}">${s.station}</b> ${s.name}<br>${TYPE_NAME[s.type] || ''} · ${state}`,
      { direction: 'top', offset: [0, -8] });
    m.on('click', () => showStation(s.station));
    markerLayer.addLayer(m);
  });
}

async function showStation(code) {
  const d = await api('/api/station/' + encodeURIComponent(code));
  if (!d.ok) return;
  const vals = d.values.map(v => `${v.element}：${v.value}（${v.ts}）`).join('<br>') || '暂无数据';
  const alarms = d.alarms.length
    ? d.alarms.map(a => `${a.ts} ${a.element} ${a.value}（${['', '蓝', '黄', '橙', '红'][a.level]}）`).join('<br>')
    : '近 24 小时无告警';
  const html = `<div class="pop">
      <h4>${d.station} ${d.name}</h4>
      <div class="pop-row">${TYPE_NAME[d.type] || d.type}${d.sub_type ? ' / ' + d.sub_type : ''}　子流域 ${d.subbasin || '-'}</div>
      <div class="pop-row">经度 ${d.lon !== null ? d.lon.toFixed(5) : '-'}　纬度 ${d.lat !== null ? d.lat.toFixed(5) : '-'}　高程 ${d.elev !== null ? d.elev + ' m' : '-'}</div>
      <div class="pop-row">安装 ${d.install_date}　最近 ${d.last_seen}</div>
      <div class="pop-row"><b>仪器：</b>${d.instruments}</div>
      <div class="pop-row"><b>最新：</b>${vals}</div>
      <div class="pop-row"><b>告警：</b>${alarms}</div>
    </div>`;
  const el = document.getElementById('mg-info');
  el.innerHTML = html;
  el.scrollIntoView({ block: 'nearest' });
}

function setLegend(kind) {
  const el = document.getElementById('mg-legend');
  if (kind === 'type') {
    el.innerHTML = '<div><span style="color:#00e5ff">●</span> 雨量站　<span style="color:#ff5470">▲</span> 流量站</div>' +
      '<div><span style="color:#ffb020">■</span> 水位站　<span style="color:#38f0d0">★</span> 水质站</div>' +
      '<div><span style="color:#b388ff">◆</span> 气象站</div>';
  } else {
    el.innerHTML = '<div><span style="color:#38f0d0">●</span> 正常</div>' +
      '<div><span style="color:#ffb020">●</span> 离线</div>' +
      '<div><span style="color:#ff5470">●</span> 告警</div>';
  }
}

initLeaflet();
