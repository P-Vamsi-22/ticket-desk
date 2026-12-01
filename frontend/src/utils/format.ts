/** Local date + time. API datetimes are explicit UTC ("…Z"), so the browser converts correctly. */
export function formatDate(iso: string): string {
  return new Date(iso).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' });
}

function span(minutes: number): string {
  if (minutes < 60) return `${minutes} min`;
  const hours = Math.round(minutes / 60);
  if (hours < 48) return `${hours} h`;
  const days = Math.round(hours / 24);
  return `${days} day${days === 1 ? '' : 's'}`;
}

/** "due in 5 h" / "due in 2 days" for an upcoming due date (display only). */
export function formatRelative(iso: string, now: number = Date.now()): string {
  const minutes = Math.round((new Date(iso).getTime() - now) / 60_000);
  if (minutes <= 0) return 'due now';
  return `due in ${span(minutes)}`;
}

/** "by 3 days" for a ticket the API already marked overdue (display only). */
export function formatOverdueBy(iso: string, now: number = Date.now()): string {
  const minutes = Math.max(1, Math.round((now - new Date(iso).getTime()) / 60_000));
  return `by ${span(minutes)}`;
}
