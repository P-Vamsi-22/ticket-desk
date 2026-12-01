// The SLA rule as a picture for the login screen: a ticket raised on Thursday, and when each
// priority is due. Weekends are hatched because the SLA clock does not run then.
// Static example that matches app/sla.py (HIGH 1, MEDIUM 3, LOW 5 business days).

const DAYS = [
  { label: 'Thu', weekend: false },
  { label: 'Fri', weekend: false },
  { label: 'Sat', weekend: true },
  { label: 'Sun', weekend: true },
  { label: 'Mon', weekend: false },
  { label: 'Tue', weekend: false },
  { label: 'Wed', weekend: false },
  { label: 'Thu', weekend: false },
];

const ROWS = [
  { name: 'High', due: 1, dueLabel: 'Fri' },
  { name: 'Medium', due: 5, dueLabel: 'Tue' },
  { name: 'Low', due: 7, dueLabel: 'Thu' },
];

export default function SlaPicture() {
  return (
    <aside className="login-aside">
      <figure className="sla-picture">
        <div className="sla-grid" aria-hidden="true">
          <span />
          {DAYS.map((day, i) => (
            <span key={i} className={`sla-day${day.weekend ? ' is-weekend' : ''}`}>
              {day.label}
            </span>
          ))}
          {ROWS.map((row) => (
            <div key={row.name} className="sla-row">
              <span className="sla-row-name">{row.name}</span>
              {DAYS.map((day, i) => (
                <span
                  key={i}
                  className={[
                    'sla-cell',
                    day.weekend ? 'is-weekend' : '',
                    i <= row.due ? 'on' : '',
                    i === 0 ? 'start' : '',
                    i === row.due ? 'due' : '',
                  ].join(' ')}
                />
              ))}
            </div>
          ))}
        </div>
        <figcaption>
          Raised on Thursday morning: high priority is due on Friday, medium on Tuesday and low
          the next Thursday. The SLA clock stops over the weekend.
        </figcaption>
      </figure>
    </aside>
  );
}
