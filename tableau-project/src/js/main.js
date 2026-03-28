// main.js — wires DOM events to modules. Assumes DATA is defined in global scope.

const state = {
  tab: 'facharzt',
  search: '',
  chamber: 'alle',
  year: 2024,
  sortCol: 'total',
  sortDir: 'desc',
  page: 1,
};

export function init(data) {
  // Tab buttons
  document.querySelectorAll('.tab').forEach(btn => {
    btn.addEventListener('click', () => {
      state.tab = btn.dataset.tab;
      state.page = 1;
      document.querySelectorAll('.tab').forEach(b => b.classList.toggle('active', b === btn));
      resetTrendChart();
      render(data);
    });
  });

  // Search input (debounced 200ms)
  let debounceTimer;
  document.getElementById('search-input').addEventListener('input', e => {
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(() => {
      state.search = e.target.value;
      state.page = 1;
      render(data);
    }, 200);
  });

  // Chamber select
  document.getElementById('chamber-select').addEventListener('change', e => {
    state.chamber = e.target.value;
    state.page = 1;
    render(data);
  });

  // Year select
  document.getElementById('year-select').addEventListener('change', e => {
    state.year = parseInt(e.target.value, 10);
    render(data);
  });

  // Chart type buttons
  document.querySelectorAll('.chart-type-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.chart-type-btn').forEach(b => b.classList.toggle('active', b === btn));
      resetTrendChart();
      render(data);
    });
  });

  // CSV export
  document.getElementById('btn-export').addEventListener('click', () => {
    const rows = filterRows(data[state.tab], { search: state.search, chamber: state.chamber, year: state.year });
    const csv = generateCsv(rows, data.years);
    const blob = new Blob(['\ufeff' + csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `facharztdaten_${state.tab}_${state.year}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  });

  render(data);
}

function getChartType() {
  const active = document.querySelector('.chart-type-btn.active');
  return active ? active.dataset.type : 'line';
}

function render(data) {
  const allRows = data[state.tab];
  const filtered = filterRows(allRows, { search: state.search, chamber: state.chamber, year: state.year });

  renderKpis(filtered, data);
  renderTrendChart(getChartType(), data.years, data.chambers, filtered, state.search);
  renderTable(filtered, data.years);
}

function renderKpis(filtered, data) {
  // Total KPI
  const total = calcTotal(filtered, state.year);
  const change = calcChange(filtered, state.year, state.year - 1);
  document.getElementById('kpi-total-value').textContent = total.toLocaleString('de-DE');
  document.getElementById('kpi-year-label').textContent = state.year;
  const changeEl = document.getElementById('kpi-change');
  if (change === null) {
    changeEl.textContent = '—';
    changeEl.className = 'kpi-change same';
  } else {
    const sign = parseFloat(change) >= 0 ? '+' : '';
    changeEl.textContent = `${sign}${change}% vs. ${state.year - 1}`;
    changeEl.className = `kpi-change ${parseFloat(change) > 0 ? 'up' : parseFloat(change) < 0 ? 'down' : 'same'}`;
  }

  // Count of distinct names
  const names = new Set(filtered.map(r => r.name));
  document.getElementById('kpi-count-value').textContent = names.size;

  // Top 3
  document.getElementById('kpi-top3-year').textContent = state.year;
  const top3 = calcTop3(filtered, state.year, 3);
  const maxCount = top3[0]?.count || 1;
  const barsEl = document.getElementById('mini-bars');
  barsEl.innerHTML = top3.map(t => `
    <div class="mini-bar-row">
      <span class="mini-bar-label" title="${t.name}">${t.name}</span>
      <div class="mini-bar-track"><div class="mini-bar-fill" style="width:${Math.round(t.count/maxCount*100)}%"></div></div>
      <span class="mini-bar-count">${t.count}</span>
    </div>`).join('');

  // Chamber comparison
  document.getElementById('kpi-chambers-year').textContent = state.year;
  const chamberTotals = calcChamberTotals(data[state.tab], state.year, data.chambers);
  const maxCh = Math.max(...chamberTotals.map(c => c.count), 1);
  const CHAMBER_COLORS_MAP = { NW: '#10b981', SW: '#34d399', NB: '#6ee7b7', SB: '#a7f3d0' };
  const chBarsEl = document.getElementById('chamber-bars');
  chBarsEl.innerHTML = chamberTotals.map(c => `
    <div class="chamber-col">
      <span class="chamber-col-count">${c.count}</span>
      <div class="chamber-col-bar" style="height:${Math.round(c.count/maxCh*54)}px;background:${CHAMBER_COLORS_MAP[c.chamber] ?? '#ccc'}"></div>
      <span class="chamber-col-label">${c.chamber}</span>
    </div>`).join('');
}

function renderTable(filtered, years) {
  const sorted = sortRows(filtered, state.sortCol, state.sortDir);
  const page = paginateRows(sorted, state.page, 25);
  const totalPages = Math.ceil(sorted.length / 25);

  // Info
  document.getElementById('table-info').textContent =
    `${sorted.length} Einträge${sorted.length !== filtered.length ? ` (gefiltert)` : ''}`;

  // Head
  const colDefs = [
    { key: 'name', label: 'Bezeichnung' },
    { key: 'chamber', label: 'Kammer' },
    ...years.map(y => ({ key: String(y), label: String(y) })),
    { key: 'total', label: 'Gesamt' },
    { key: '_trend', label: 'Trend', nosort: true },
  ];
  const thead = document.getElementById('table-head');
  thead.innerHTML = '<tr>' + colDefs.map(c => {
    if (c.nosort) return `<th>${c.label}</th>`;
    const cls = state.sortCol === c.key ? `sort-${state.sortDir}` : '';
    return `<th class="${cls}" data-col="${c.key}" style="cursor:pointer">${c.label}</th>`;
  }).join('') + '</tr>';

  thead.querySelectorAll('th[data-col]').forEach(th => {
    th.addEventListener('click', () => {
      if (state.sortCol === th.dataset.col) {
        state.sortDir = state.sortDir === 'asc' ? 'desc' : 'asc';
      } else {
        state.sortCol = th.dataset.col;
        state.sortDir = 'desc';
      }
      state.page = 1;
      renderTable(filtered, years);
    });
  });

  // Body
  const tbody = document.getElementById('table-body');
  tbody.innerHTML = page.map(r => `<tr>
    <td>${r.name}</td>
    <td>${r.chamber}</td>
    ${years.map(y => `<td>${r.counts[String(y)] ?? 0}</td>`).join('')}
    <td>${r.total}</td>
    <td class="trend-${r.trend}">${trendArrow(r.trend)}</td>
  </tr>`).join('');

  // Pagination
  const pag = document.getElementById('pagination');
  if (totalPages <= 1) { pag.innerHTML = ''; return; }
  const pages = [];
  pages.push(`<button class="page-btn" ${state.page === 1 ? 'disabled' : ''} data-page="${state.page - 1}">‹</button>`);
  for (let p = 1; p <= totalPages; p++) {
    pages.push(`<button class="page-btn ${p === state.page ? 'active' : ''}" data-page="${p}">${p}</button>`);
  }
  pages.push(`<button class="page-btn" ${state.page === totalPages ? 'disabled' : ''} data-page="${state.page + 1}">›</button>`);
  pag.innerHTML = pages.join('');
  pag.querySelectorAll('.page-btn:not([disabled])').forEach(btn => {
    btn.addEventListener('click', () => {
      state.page = parseInt(btn.dataset.page, 10);
      renderTable(filtered, years);
    });
  });
}

// Bootstrap when DOM is ready
if (typeof DATA !== 'undefined') {
  init(DATA);
}
