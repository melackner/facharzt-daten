/**
 * Sum counts for a given year across all rows.
 * @param {Array} rows
 * @param {number} year
 * @returns {number}
 */
export function calcTotal(rows, year) {
  return rows.reduce((sum, r) => sum + (r.counts[String(year)] ?? 0), 0);
}

/**
 * Percentage change between two years. Returns null if prevYear total is 0.
 * @param {Array} rows
 * @param {number} year
 * @param {number} prevYear
 * @returns {string|null}
 */
export function calcChange(rows, year, prevYear) {
  const curr = calcTotal(rows, year);
  const prev = calcTotal(rows, prevYear);
  if (prev === 0) return null;
  return ((curr - prev) / prev * 100).toFixed(1);
}

/**
 * Returns top N rows sorted by count for given year.
 * @param {Array} rows
 * @param {number} year
 * @param {number} n
 * @returns {Array<{name:string, count:number}>}
 */
export function calcTop3(rows, year, n = 3) {
  return [...rows]
    .sort((a, b) => (b.counts[String(year)] ?? 0) - (a.counts[String(year)] ?? 0))
    .slice(0, n)
    .map(r => ({ name: r.name, count: r.counts[String(year)] ?? 0 }));
}

/**
 * Returns total count per chamber for a given year.
 * @param {Array} rows
 * @param {number} year
 * @param {string[]} chambers
 * @returns {Array<{chamber:string, count:number}>}
 */
export function calcChamberTotals(rows, year, chambers) {
  return chambers.map(ch => ({
    chamber: ch,
    count: rows
      .filter(r => r.chamber === ch)
      .reduce((sum, r) => sum + (r.counts[String(year)] ?? 0), 0),
  }));
}

/**
 * Returns display arrow for trend string.
 * @param {'up'|'down'|'same'} trend
 * @returns {string}
 */
export function trendArrow(trend) {
  if (trend === 'up') return '▲';
  if (trend === 'down') return '▼';
  return '—';
}
