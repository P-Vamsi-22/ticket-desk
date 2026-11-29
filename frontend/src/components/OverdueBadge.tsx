/** "Overdue" marker: icon + text, so it never relies on colour alone (spec 001 FR-007). */
export default function OverdueBadge() {
  return (
    <span className="badge overdue">
      <svg viewBox="0 0 16 16" width="12" height="12" aria-hidden="true" focusable="false">
        <path
          fill="currentColor"
          d="M8 1a7 7 0 1 0 0 14A7 7 0 0 0 8 1Zm.75 3.5v4.25h-1.5V4.5h1.5ZM8 11.75a.9.9 0 1 1 0-1.8.9.9 0 0 1 0 1.8Z"
        />
      </svg>
      Overdue
    </span>
  );
}
