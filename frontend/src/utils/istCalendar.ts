// Calendar helpers for drawing the due line. Display only: due dates and the overdue flag
// always come from the API (app/sla.py); nothing here decides when a ticket is due.

const IST_OFFSET_MS = (5 * 60 + 30) * 60_000;
const DAY_MS = 86_400_000;

/** 'YYYY-MM-DD' of the IST calendar day an instant falls on. */
export function istDayKey(value: string | number | Date): string {
  const ms = new Date(value).getTime();
  return new Date(ms + IST_OFFSET_MS).toISOString().slice(0, 10);
}

function keyToNoonUtc(key: string): number {
  return Date.parse(`${key}T12:00:00Z`);
}

function addDays(key: string, days: number): string {
  return new Date(keyToNoonUtc(key) + days * DAY_MS).toISOString().slice(0, 10);
}

function isWeekend(key: string): boolean {
  const day = new Date(keyToNoonUtc(key)).getUTCDay();
  return day === 0 || day === 6;
}

const dayLabel = new Intl.DateTimeFormat('en-IN', {
  timeZone: 'UTC',
  weekday: 'short',
  day: 'numeric',
  month: 'short',
});

export type DueColumn =
  | { kind: 'overdue'; id: 'overdue' }
  | { kind: 'day'; id: string; label: string; isToday: boolean }
  | { kind: 'weekend'; id: string }
  | { kind: 'later'; id: 'later' };

/** Overdue | Today | next `businessDays` working days (weekend drawn as a gap) | Later. */
export function dueColumns(now: number, businessDays = 4): DueColumn[] {
  const today = istDayKey(now);
  const columns: DueColumn[] = [
    { kind: 'overdue', id: 'overdue' },
    { kind: 'day', id: today, label: dayLabel.format(keyToNoonUtc(today)), isToday: true },
  ];
  let key = today;
  let added = 0;
  let skipped = false;
  while (added < businessDays) {
    key = addDays(key, 1);
    if (isWeekend(key)) {
      skipped = true;
      continue;
    }
    if (skipped) {
      columns.push({ kind: 'weekend', id: `weekend-${key}` });
      skipped = false;
    }
    columns.push({ kind: 'day', id: key, label: dayLabel.format(keyToNoonUtc(key)), isToday: false });
    added += 1;
  }
  columns.push({ kind: 'later', id: 'later' });
  return columns;
}

/** True when an instant falls on today's IST calendar day (display only). */
export function isTodayIst(value: string, now: number = Date.now()): boolean {
  return istDayKey(value) === istDayKey(now);
}
