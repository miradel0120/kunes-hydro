/* ---------- 通用 ---------- */
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const fmt = (v, d = 1) => (v === null || v === undefined || v === '-' ? '-' : Number(v).toFixed(d));
const api = (u, opt) => fetch(u, opt).then(r => {
  if (r.status === 401) { location.href = '/login'; throw new Error('401'); }
  return r.json();
});

function clock() {
  const el = $('#clock'); if (!el) return;
  const d = new Date();
  el.textContent = d.toLocaleTimeString('zh-CN', { hour12: false });
}
setInterval(clock, 1000); clock();

/* ---------- SVG 图表 ---------- */
function svgEl(tag, attrs) {
  const e = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (const k in attrs) e.setAttribute(k, attrs[k]);
  return e;
}

function barChart(box, items, opt = {}) {
  const w = box.clientWidth || 600, h = box.clientHeight || 250;
  const pad = { l: 40, r: 12, t: 18, b: 34 };
  const iw = w - pad.l - pad.r, ih = h - pad.t - pad.b;
  const max = Math.max(1, ...items.map(i => i.value)) * 1.15;
  box.innerHTML = '';
  const svg = svgEl('svg', { viewBox: `0 0 ${w} ${h}`, width: '100%', height: '100%' });
  for (let i = 0; i <= 4; i++) {
    const y = pad.t + ih - ih * i / 4;
    svg.appendChild(svgEl('line', { x1: pad.l, y1: y, x2: w - pad.r, y2: y, stroke: 'rgba(0,229,255,.12)' }));
    const t = svgEl('text', { x: pad.l - 6, y: y + 4, fill: '#6f95b3', 'font-size': 10, 'text-anchor': 'end' });
    t.textContent = (max * i / 4).toFixed(0);
    svg.appendChild(t);
  }
  const bw = Math.min(34, iw / items.length * 0.55);
  items.forEach((it, i) => {
    const cx = pad.l + iw * (i + 0.5) / items.length;
    const bh = ih * it.value / max;
    const g = svgEl('linearGradient', { id: 'bg' + i, x1: 0, y1: 0, x2: 0, y2: 1 });
    g.appendChild(svgEl('stop', { offset: '0%', 'stop-color': '#38f0d0' }));
    g.appendChild(svgEl('stop', { offset: '100%', 'stop-color': 'rgba(0,229,255,.25)' }));
    svg.appendChild(g);
    svg.appendChild(svgEl('rect', {
      x: cx - bw / 2, y: pad.t + ih - bh, width: bw, height: Math.max(1, bh),
      fill: `url(#bg${i})`, rx: 3
    }));
    const lb = svgEl('text', { x: cx, y: h - 12, fill: '#8fb6d2', 'font-size': 10, 'text-anchor': 'middle' });
    lb.textContent = it.station;
    svg.appendChild(lb);
    if (it.value > 0) {
      const vt = svgEl('text', { x: cx, y: pad.t + ih - bh - 5, fill: '#d9f2ff', 'font-size': 10, 'text-anchor': 'middle' });
      vt.textContent = it.value;
      svg.appendChild(vt);
    }
  });
  box.appendChild(svg);
}

function lineChart(box, series, opt = {}) {
  const w = box.clientWidth || 600, h = box.clientHeight || 250;
  const pad = { l: 44, r: 14, t: 18, b: 30 };
  const iw = w - pad.l - pad.r, ih = h - pad.t - pad.b;
  const all = Object.values(series).flat();
  if (!all.length) { box.innerHTML = '<div class="empty">暂无数据</div>'; return; }
  const values = all.map(a => a[1]);
  const max = Math.max(...values) * 1.15, min = Math.min(...values) * 0.9;
  box.innerHTML = '';
  const svg = svgEl('svg', { viewBox: `0 0 ${w} ${h}`, width: '100%', height: '100%' });
  for (let i = 0; i <= 4; i++) {
    const y = pad.t + ih - ih * i / 4;
    svg.appendChild(svgEl('line', { x1: pad.l, y1: y, x2: w - pad.r, y2: y, stroke: 'rgba(0,229,255,.12)' }));
    const t = svgEl('text', { x: pad.l - 6, y: y + 4, fill: '#6f95b3', 'font-size': 10, 'text-anchor': 'end' });
    t.textContent = (min + (max - min) * i / 4).toFixed(0);
    svg.appendChild(t);
  }
  const colors = ['#00e5ff', '#38f0d0', '#ffb020', '#ff5470'];
  let ci = 0;
  for (const name in series) {
    const pts = series[name];
    if (!pts.length) continue;
    const n = pts.length;
    const X = i => pad.l + (n === 1 ? iw / 2 : iw * i / (n - 1));
    const Y = v => pad.t + ih - ih * (v - min) / (max - min || 1);
    const d = pts.map((p, i) => `${i ? 'L' : 'M'}${X(i).toFixed(1)},${Y(p[1]).toFixed(1)}`).join(' ');
    const gid = 'lg' + (ci);
    const grad = svgEl('linearGradient', { id: gid, x1: 0, y1: 0, x2: 0, y2: 1 });
    grad.appendChild(svgEl('stop', { offset: '0%', 'stop-color': colors[ci % 4], 'stop-opacity': .35 }));
    grad.appendChild(svgEl('stop', { offset: '100%', 'stop-color': colors[ci % 4], 'stop-opacity': 0 }));
    svg.appendChild(grad);
    if (Object.keys(series).length === 1) {
      svg.appendChild(svgEl('path', {
        d: d + ` L${X(n - 1)},${pad.t + ih} L${X(0)},${pad.t + ih} Z`, fill: `url(#${gid})`
      }));
    }
    svg.appendChild(svgEl('path', { d, fill: 'none', stroke: colors[ci % 4], 'stroke-width': 2, 'stroke-linejoin': 'round' }));
    const lg = svgEl('text', { x: pad.l + 10 + ci * 72, y: pad.t + 12, fill: colors[ci % 4], 'font-size': 11 });
    lg.textContent = '— ' + name;
    svg.appendChild(lg);
    ci++;
  }
  if (series[Object.keys(series)[0]] && series[Object.keys(series)[0]].length) {
    const first = series[Object.keys(series)[0]];
    const f = svgEl('text', { x: pad.l, y: h - 10, fill: '#7fa6c4', 'font-size': 10 });
    f.textContent = first[0][0];
    const l = svgEl('text', { x: w - pad.r, y: h - 10, fill: '#7fa6c4', 'font-size': 10, 'text-anchor': 'end' });
    l.textContent = first[first.length - 1][0];
    svg.appendChild(f); svg.appendChild(l);
  }
  box.appendChild(svg);
}

/* ---------- 地图拾取 ---------- */
async function initPicker(cb) {
  const canvas = $('#mapCanvas');
  if (!canvas) return;
  const bounds = await api('/api/map/bounds');
  const img = new Image();
  img.src = '/static/map/basin_pick.jpg';

  img.onerror = () => {
    const h = $('#map-hint');
    if (h) h.textContent = '底图加载失败，请检查 /static/map/basin_pick.jpg';
  };

  img.onload = () => {
    const W = 960, H = Math.round(W * img.naturalHeight / img.naturalWidth);
    canvas.width = W; canvas.height = H;
    const ctx = canvas.getContext('2d');

    const lonOf = x => bounds.west + (bounds.east - bounds.west) * x / W;
    const latOf = y => bounds.north - (bounds.north - bounds.south) * y / H;

    function draw(mx, my) {
      ctx.clearRect(0, 0, W, H);
      ctx.drawImage(img, 0, 0, W, H);

      // 经纬网 + 刻度
      ctx.lineWidth = 1;
      ctx.font = '11px Microsoft YaHei';
      for (let i = 1; i < 6; i++) {
        const x = W * i / 6, y = H * i / 6;
        ctx.strokeStyle = 'rgba(0,229,255,.28)';
        ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke();

        ctx.fillStyle = 'rgba(210,245,255,.85)';
        ctx.fillText(lonOf(x).toFixed(2) + '°E', x + 4, 13);
        ctx.fillText(latOf(y).toFixed(2) + '°N', 4, y - 4);
      }

      // 十字准星（跟随鼠标）
      if (mx !== undefined) {
        ctx.strokeStyle = 'rgba(0,229,255,.45)';
        ctx.setLineDash([4, 4]);
        ctx.beginPath(); ctx.moveTo(mx, 0); ctx.lineTo(mx, H); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(0, my); ctx.lineTo(W, my); ctx.stroke();
        ctx.setLineDash([]);
      }
    }

    function dropMarker(mx, my) {
      draw(mx, my);
      ctx.beginPath(); ctx.arc(mx, my, 15, 0, Math.PI * 2);
      ctx.strokeStyle = 'rgba(0,229,255,.45)'; ctx.lineWidth = 1.5; ctx.stroke();
      ctx.beginPath(); ctx.arc(mx, my, 7, 0, Math.PI * 2);
      ctx.fillStyle = '#00e5ff'; ctx.fill();
      ctx.strokeStyle = '#02101d'; ctx.lineWidth = 2; ctx.stroke();
    }

    draw();

    canvas.addEventListener('mousemove', ev => {
      const r = canvas.getBoundingClientRect();
      const x = (ev.clientX - r.left) * W / r.width;
      const y = (ev.clientY - r.top) * H / r.height;
      draw(x, y);
      const h = $('#map-hint');
      if (h && !canvas.dataset.picked) h.textContent = lonOf(x).toFixed(5) + '°E, ' + latOf(y).toFixed(5) + '°N';
    });

    canvas.addEventListener('click', ev => {
      const r = canvas.getBoundingClientRect();
      const x = (ev.clientX - r.left) * W / r.width;
      const y = (ev.clientY - r.top) * H / r.height;
      dropMarker(x, y);
      canvas.dataset.picked = '1';
      const lon = lonOf(x), lat = latOf(y);
      const h = $('#map-hint');
      if (h) h.textContent = '已选：' + lon.toFixed(5) + '°E, ' + lat.toFixed(5) + '°N';
      cb(lon, lat);
    });
  };
}

/* ---------- 表格 ---------- */
function renderRows(tbody, rows, cols) {
  if (!rows.length) {
    tbody.innerHTML = `<tr><td colspan="${cols.length}"><div class="empty">暂无数据</div></td></tr>`;
    return;
  }
  tbody.innerHTML = rows.map(r => '<tr>' + cols.map(c => `<td>${c(r)}</td>`).join('') + '</tr>').join('');
}
