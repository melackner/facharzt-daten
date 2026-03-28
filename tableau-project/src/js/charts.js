// charts.js — thin Chart.js wrappers. Tested via Playwright (CDN dependency).

const CHAMBER_COLORS = {
  NW: '#10b981',
  SW: '#34d399',
  NB: '#6ee7b7',
  SB: '#a7f3d0',
};

let trendChartInstance = null;

/**
 * Renders (or updates) the trend line/bar chart.
 * @param {string} type - 'line' | 'bar'
 * @param {number[]} years
 * @param {string[]} chambers
 * @param {Array} filteredRows - already-filtered rows
 * @param {string} search - current search string (for subtitle)
 */
export function renderTrendChart(type, years, chambers, filteredRows, search) {
  const canvas = document.getElementById('trend-chart');
  if (!canvas) return;

  // Build one dataset per chamber
  const datasets = chambers.map(ch => {
    const chRows = filteredRows.filter(r => r.chamber === ch);
    const data = years.map(y => chRows.reduce((s, r) => s + (r.counts[String(y)] ?? 0), 0));
    return {
      label: ch,
      data,
      borderColor: CHAMBER_COLORS[ch] ?? '#888',
      backgroundColor: CHAMBER_COLORS[ch] ?? '#888',
      tension: 0.3,
      fill: false,
      pointRadius: 4,
    };
  });

  if (trendChartInstance) {
    trendChartInstance.data.datasets = datasets;
    trendChartInstance.config.type = type;
    trendChartInstance.update();
    return;
  }

  trendChartInstance = new Chart(canvas, {
    type,
    data: { labels: years.map(String), datasets },
    options: {
      responsive: true,
      plugins: {
        legend: { position: 'top' },
        tooltip: { mode: 'index', intersect: false },
      },
      scales: {
        y: { beginAtZero: true, title: { display: true, text: 'Anzahl Ärzte' } },
      },
    },
  });

  // Update subtitle
  const sub = document.getElementById('chart-sub');
  if (sub) {
    const chamberLabel = 'Alle Kammern';
    const searchLabel = search.trim() ? `· Suche: „${search.trim()}"` : '';
    sub.textContent = `${search.trim() || 'Alle Bezeichnungen'} · ${chamberLabel} · ${years[0]}–${years[years.length - 1]} ${searchLabel}`;
  }
}

/**
 * Resets the chart instance (call when tab or data changes).
 */
export function resetTrendChart() {
  if (trendChartInstance) {
    trendChartInstance.destroy();
    trendChartInstance = null;
  }
}
