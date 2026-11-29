/** Local date + time. API datetimes are explicit UTC ("…Z"), so the browser converts correctly. */
export function formatDate(iso: string): string {
  return new Date(iso).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' });
}

/** "due in 5 h" / "due in 2 days" for an upcoming due date (display only). */
export function formatRelative(iso: string, now: number = Date.now()): string {
  const minutes = Math.round((new Date(iso).getTime() - now) / 60_000);
  if (minutes <= 0) return 'due now';
  if (minutes < 60) return `due in ${minutes} min`;
  const hours = Math.round(minutes / 60);
  if (hours < 48) return `due in ${hours} h`;
  return `due in ${Math.round(hours / 24)} days`;
}
