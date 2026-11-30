import { describe, expect, it } from '@jest/globals';
import { DATA_HEADER, labelsToCsv, parseDataCsv, parseLabelsCsv, rowsToCsv } from '../storage/csv';
import type { Row } from '../lib/types';

const row: Row = {
  t_ms: 1731830400123,
  ax: 0.12345,
  ay: -0.5,
  az: 9.81,
  gx: 0,
  gy: 0,
  gz: 9.8,
  lat: 33.8999123,
  lon: 35.4781456,
  speed_mps: 12.345,
  gps_acc_m: 4.56,
  label: 'pothole',
};

describe('data csv', () => {
  it('round-trips a row', () => {
    const text = DATA_HEADER + '\n' + rowsToCsv([row, { ...row, t_ms: row.t_ms + 20, lat: null, lon: null, label: '' }]);
    const [a, b] = parseDataCsv(text);
    expect(a.t_ms).toBe(row.t_ms);
    expect(a.ax).toBeCloseTo(0.1235, 4);
    expect(a.lat).toBeCloseTo(33.8999123, 7);
    expect(a.label).toBe('pothole');
    expect(b.lat).toBeNull();
    expect(b.label).toBe('');
  });
  it('has 15 columns matching the header', () => {
    expect(rowsToCsv([row]).trim().split(',')).toHaveLength(DATA_HEADER.split(',').length);
  });
  it('skips a torn last line after a crash', () => {
    const text = DATA_HEADER + '\n' + rowsToCsv([row]) + '1731830400143,0.1,0.2';
    expect(parseDataCsv(text)).toHaveLength(1);
  });
});

describe('rotation rate columns', () => {
  it('round-trips wx, wy, wz', () => {
    const [a] = parseDataCsv(DATA_HEADER + '\n' + rowsToCsv([{ ...row, wx: 0.01234, wy: -0.5, wz: 2 }]));
    expect(a.wx).toBeCloseTo(0.01234, 5);
    expect(a.wy).toBeCloseTo(-0.5, 5);
    expect(a.wz).toBeCloseTo(2, 5);
  });
  it('still reads drives recorded before rotation rate existed (12 columns)', () => {
    const old = '1731830400123,0.1235,-0.5,9.81,0,0,9.8,33.8999123,35.4781456,12.35,4.6,pothole\n';
    const [a] = parseDataCsv('header\n' + old);
    expect(a.ax).toBeCloseTo(0.1235, 4);
    expect(a.label).toBe('pothole');
    expect(a.wx).toBeUndefined();
  });
});

describe('labels csv', () => {
  it('round-trips with and without GPS, and ignores unknown classes', () => {
    const text = labelsToCsv([
      { t_ms: 10, label: 'speed_bump', lat: 33.8999123, lon: 35.4781456 },
      { t_ms: 20, label: 'rough', lat: null, lon: null },
    ]);
    expect(parseLabelsCsv(text + '30,bogus,,\n')).toEqual([
      { t_ms: 10, label: 'speed_bump', lat: 33.8999123, lon: 35.4781456 },
      { t_ms: 20, label: 'rough', lat: null, lon: null },
    ]);
  });
  it('reads the old two-column format', () => {
    expect(parseLabelsCsv('t_ms,label\n5,pothole\n')).toEqual([{ t_ms: 5, label: 'pothole', lat: null, lon: null }]);
  });
  it('empty file is just a header', () => {
    expect(labelsToCsv([])).toBe('t_ms,label,lat,lon\n');
  });
});
