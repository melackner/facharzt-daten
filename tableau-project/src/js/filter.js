/**
 * Filters rows by chamber and search string.
 * @param {Array<{name:string, chamber:string, counts:Object, total:number, trend:string}>} rows
 * @param {{search:string, chamber:string, year:string}} filters
 * @returns {Array}
 */
export function filterRows(rows, filters) {
  let result = rows;
  if (filters.chamber && filters.chamber !== 'alle') {
    result = result.filter(r => r.chamber === filters.chamber);
  }
  if (filters.search && filters.search.trim() !== '') {
    const q = filters.search.trim().toLowerCase();
    result = result.filter(r => r.name.toLowerCase().includes(q));
  }
  return result;
}
