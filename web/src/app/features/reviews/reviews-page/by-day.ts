import { ReviewedTitle } from '../../../core/api/api';

export interface Day {
  readonly label: string;
  readonly items: readonly ReviewedTitle[];
}

/** Items already newest first, under the day each was written, in the reader's own time zone. */
export function byDay(
  items: readonly ReviewedTitle[],
  language: string,
  now = new Date(),
): readonly Day[] {
  const days: { label: string; items: ReviewedTitle[] }[] = [];
  for (const item of items) {
    const label = dayLabel(item.written_at, language, now);
    const last = days.at(-1);
    if (last?.label === label) last.items.push(item);
    else days.push({ label, items: [item] });
  }
  return days;
}

function dayLabel(written: string | null, language: string, now: Date): string {
  if (!written) return '';
  const date = new Date(written);
  // Calendar days, not periods of 24 hours: rounding absorbs a change of daylight saving.
  const midnight = (d: Date) => new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime();
  const ago = Math.round((midnight(now) - midnight(date)) / 86_400_000);
  let label: string;
  if (ago <= 1) {
    label = new Intl.RelativeTimeFormat(language, { numeric: 'auto' }).format(-ago, 'day');
  } else if (ago < 7) {
    label = date.toLocaleDateString(language, { weekday: 'long' });
  } else {
    label = date.toLocaleDateString(language, {
      day: 'numeric',
      month: 'long',
      year: date.getFullYear() === now.getFullYear() ? undefined : 'numeric',
    });
  }
  return label.charAt(0).toUpperCase() + label.slice(1);
}
