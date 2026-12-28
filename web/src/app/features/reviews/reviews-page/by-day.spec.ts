import { ReviewedTitle } from '../../../core/api/api';
import { byDay } from './by-day';

const at = (written_at: string) => ({ written_at }) as ReviewedTitle;

describe('byDay', () => {
  it('names the day the way a person would', () => {
    // A Monday, so that the weekday below is known.
    const now = new Date(2026, 11, 28, 1, 0);
    const written = [
      '2026-12-28T00:10',
      '2026-12-27T23:50',
      '2026-12-22T12:00',
      '2025-12-01T12:00',
    ];

    const days = byDay(written.map(at), 'en', now);

    expect(days.map((d) => d.label)).toEqual(['Today', 'Yesterday', 'Tuesday', 'December 1, 2025']);
  });

  it('keeps one day together across two pages', () => {
    const now = new Date(2026, 11, 28, 20, 0);

    const days = byDay([at('2026-12-28T10:00'), at('2026-12-28T09:00')], 'pt', now);

    expect(days.map((d) => [d.label, d.items.length])).toEqual([['Hoje', 2]]);
  });
});
