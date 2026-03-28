/**
 * Returns a sorted copy of rows.
 * @param {Array} rows
 * @param {string} col - 'name' | 'chamber' | 'total' | year string e.g. '2024'
 * @param {'asc'|'desc'} dir
 * @returns {Array}
 */
export function sortRows(rows, col, dir) {
  return [...rows].sort((a, b) => {
    if (col === 'name' || col === 'chamber') {
      return dir === 'asc'
        ? a[col].localeCompare(b[col], 'de')
        : b[col].localeCompare(a[col], 'de');
    }
    const va = col === 'total' ? a.total : (a.counts[col] ?? 0);
    const vb = col === 'total' ? b.total : (b.counts[col] ?? 0);
    return dir === 'asc' ? va - vb : vb - va;
  });
}

/**
 * Returns a single page of rows (1-indexed).
 * @param {Array} rows
 * @param {number} page - 1-indexed
 * @param {number} pageSize
 * @returns {Array}
 */
export function paginateRows(rows, page, pageSize = 25) {
  const start = (page - 1) * pageSize;
  return rows.slice(start, start + pageSize);
}

/**
 * Generates a CSV string from rows.
 * @param {Array} rows
 * @param {number[]} years
 * @returns {string}
 */
export function generateCsv(rows, years) {
  const header = ['Bezeichnung', 'Kammer', ...years.map(String), 'Trend'];
  const lines = [header.join(',')];
  for (const r of rows) {
    const yearCols = years.map(y => r.counts[String(y)] ?? 0);
    const name = `"${r.name.replace(/"/g, '""')}"`;
    lines.push([name, r.chamber, ...yearCols, r.trend].join(','));
  }
  return lines.join('\n');
}
