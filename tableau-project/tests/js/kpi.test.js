import { calcTotal, calcChange, calcTop3, calcChamberTotals, trendArrow } from '../../src/js/kpi.js';

const ROWS = [
  { name: 'Allgemeinmedizin', chamber: 'NW', counts: {'2023': 70, '2024': 73}, total: 73, trend: 'up' },
  { name: 'Anästhesiologie',  chamber: 'NW', counts: {'2023': 41, '2024': 40}, total: 40, trend: 'down' },
  { name: 'Augenheilkunde',   chamber: 'NW', counts: {'2023': 15, '2024': 16}, total: 16, trend: 'up' },
  { name: 'Allgemeinmedizin', chamber: 'SW', counts: {'2023': 50, '2024': 55}, total: 55, trend: 'up' },
  { name: 'Anästhesiologie',  chamber: 'SW', counts: {'2023': 30, '2024': 30}, total: 30, trend: 'same' },
];

describe('calcTotal', () => {
  it('sums counts for given year across all rows', () => {
    expect(calcTotal(ROWS, 2024)).toBe(73 + 40 + 16 + 55 + 30);
  });

  it('returns 0 for year with no data', () => {
    expect(calcTotal(ROWS, 2000)).toBe(0);
  });

  it('returns 0 for empty rows', () => {
    expect(calcTotal([], 2024)).toBe(0);
  });
});

describe('calcChange', () => {
  it('returns positive string when count increased', () => {
    const nwRows = ROWS.filter(r => r.chamber === 'NW');
    expect(parseFloat(calcChange(nwRows, 2024, 2023))).toBeGreaterThan(0);
  });

  it('returns null when previous year total is 0', () => {
    expect(calcChange(ROWS, 2024, 2000)).toBeNull();
  });
});

describe('calcTop3', () => {
  it('returns top 3 by count for given year', () => {
    const top = calcTop3(ROWS, 2024);
    expect(top).toHaveLength(3);
    expect(top[0].count).toBe(73);
  });

  it('respects n parameter', () => {
    expect(calcTop3(ROWS, 2024, 2)).toHaveLength(2);
  });

  it('does not mutate original array', () => {
    const copy = [...ROWS];
    calcTop3(ROWS, 2024);
    expect(ROWS).toEqual(copy);
  });
});

describe('calcChamberTotals', () => {
  it('returns one entry per chamber with summed counts', () => {
    const result = calcChamberTotals(ROWS, 2024, ['NW', 'SW', 'NB', 'SB']);
    expect(result).toHaveLength(4);
    const nw = result.find(r => r.chamber === 'NW');
    expect(nw.count).toBe(73 + 40 + 16);
    const sw = result.find(r => r.chamber === 'SW');
    expect(sw.count).toBe(55 + 30);
    const nb = result.find(r => r.chamber === 'NB');
    expect(nb.count).toBe(0);
  });
});

describe('trendArrow', () => {
  it('returns ▲ for up', () => expect(trendArrow('up')).toBe('▲'));
  it('returns ▼ for down', () => expect(trendArrow('down')).toBe('▼'));
  it('returns — for same', () => expect(trendArrow('same')).toBe('—'));
});
