import { filterRows } from '../../src/js/filter.js';

const ROWS = [
  { name: 'Allgemeinmedizin',   chamber: 'NW', counts: {'2024': 70}, total: 70, trend: 'up' },
  { name: 'Anästhesiologie',    chamber: 'NW', counts: {'2024': 42}, total: 42, trend: 'down' },
  { name: 'Allgemeinmedizin',   chamber: 'SW', counts: {'2024': 55}, total: 55, trend: 'up' },
  { name: 'Augenheilkunde',     chamber: 'NB', counts: {'2024': 16}, total: 16, trend: 'same' },
];

describe('filterRows', () => {
  it('returns all rows when no filters active', () => {
    expect(filterRows(ROWS, { search: '', chamber: 'alle', year: '2024' })).toHaveLength(4);
  });

  it('filters by chamber', () => {
    const result = filterRows(ROWS, { search: '', chamber: 'NW', year: '2024' });
    expect(result).toHaveLength(2);
    expect(result.every(r => r.chamber === 'NW')).toBe(true);
  });

  it('filters by search (case-insensitive, substring)', () => {
    const result = filterRows(ROWS, { search: 'allgemein', chamber: 'alle', year: '2024' });
    expect(result).toHaveLength(2);
    expect(result.every(r => r.name.toLowerCase().includes('allgemein'))).toBe(true);
  });

  it('filters by search and chamber combined', () => {
    const result = filterRows(ROWS, { search: 'allgemein', chamber: 'NW', year: '2024' });
    expect(result).toHaveLength(1);
    expect(result[0].chamber).toBe('NW');
  });

  it('returns empty array when no match', () => {
    const result = filterRows(ROWS, { search: 'xyz_no_match', chamber: 'alle', year: '2024' });
    expect(result).toHaveLength(0);
  });

  it('trims whitespace from search string', () => {
    const result = filterRows(ROWS, { search: '  allgemein  ', chamber: 'alle', year: '2024' });
    expect(result).toHaveLength(2);
  });

  it('does not mutate original array', () => {
    const original = [...ROWS];
    filterRows(ROWS, { search: 'allgemein', chamber: 'NW', year: '2024' });
    expect(ROWS).toEqual(original);
  });
});
