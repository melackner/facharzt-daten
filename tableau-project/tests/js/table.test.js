import { sortRows, paginateRows, generateCsv } from '../../src/js/table.js';

const ROWS = [
  { name: 'Chirurgie',         chamber: 'NW', counts: {'2024': 30}, total: 30, trend: 'up' },
  { name: 'Allgemeinmedizin',  chamber: 'SW', counts: {'2024': 73}, total: 73, trend: 'up' },
  { name: 'Anästhesiologie',   chamber: 'NB', counts: {'2024': 42}, total: 42, trend: 'down' },
];

describe('sortRows', () => {
  it('sorts by name ascending', () => {
    const sorted = sortRows(ROWS, 'name', 'asc');
    expect(sorted.map(r => r.name)).toEqual(['Allgemeinmedizin', 'Anästhesiologie', 'Chirurgie']);
  });

  it('sorts by name descending', () => {
    const sorted = sortRows(ROWS, 'name', 'desc');
    expect(sorted[0].name).toBe('Chirurgie');
  });

  it('sorts by year column numerically', () => {
    const sorted = sortRows(ROWS, '2024', 'desc');
    expect(sorted[0].total).toBe(73);
    expect(sorted[2].total).toBe(30);
  });

  it('sorts by total descending', () => {
    const sorted = sortRows(ROWS, 'total', 'desc');
    expect(sorted[0].total).toBe(73);
  });

  it('sorts by chamber ascending', () => {
    const sorted = sortRows(ROWS, 'chamber', 'asc');
    expect(sorted[0].chamber).toBe('NB');
  });

  it('does not mutate original array', () => {
    const first = ROWS[0].name;
    sortRows(ROWS, 'name', 'asc');
    expect(ROWS[0].name).toBe(first);
  });
});

describe('paginateRows', () => {
  const many = Array.from({ length: 60 }, (_, i) => ({ name: `Row${i}`, chamber: 'NW', counts: {}, total: i, trend: 'same' }));

  it('returns page 1 with 25 items', () => {
    expect(paginateRows(many, 1, 25)).toHaveLength(25);
    expect(paginateRows(many, 1, 25)[0].name).toBe('Row0');
  });

  it('returns page 2 with correct offset', () => {
    const p2 = paginateRows(many, 2, 25);
    expect(p2).toHaveLength(25);
    expect(p2[0].name).toBe('Row25');
  });

  it('returns remaining items on last page', () => {
    expect(paginateRows(many, 3, 25)).toHaveLength(10);
  });

  it('returns empty array for page beyond data', () => {
    expect(paginateRows(many, 4, 25)).toHaveLength(0);
  });
});

describe('generateCsv', () => {
  it('includes header row with year columns', () => {
    const csv = generateCsv(ROWS, [2024]);
    const lines = csv.split('\n');
    expect(lines[0]).toBe('Bezeichnung,Kammer,2024,Trend');
  });

  it('includes one data row per entry', () => {
    const csv = generateCsv(ROWS, [2024]);
    expect(csv.split('\n')).toHaveLength(4); // header + 3 rows
  });

  it('wraps names with commas in quotes', () => {
    const rows = [{ name: 'Sprach-, Stimm- und Hörstörungen', chamber: 'NW', counts: {'2024': 1}, total: 1, trend: 'same' }];
    const csv = generateCsv(rows, [2024]);
    expect(csv).toContain('"Sprach-, Stimm- und Hörstörungen"');
  });

  it('escapes double quotes in names', () => {
    const rows = [{ name: 'Name "with" quotes', chamber: 'NW', counts: {'2024': 1}, total: 1, trend: 'same' }];
    const csv = generateCsv(rows, [2024]);
    expect(csv).toContain('"Name ""with"" quotes"');
  });

  it('uses 0 for missing year counts', () => {
    const rows = [{ name: 'Test', chamber: 'NW', counts: {}, total: 0, trend: 'same' }];
    const csv = generateCsv(rows, [2024]);
    expect(csv.split('\n')[1]).toContain(',0,');
  });
});
