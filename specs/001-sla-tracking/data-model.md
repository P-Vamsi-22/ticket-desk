# Data Model: SLA Tracking

## Ticket (existing) — changes

| Field | Type | Rule |
| --- | --- | --- |
| `due_at` | DateTime (UTC), NOT NULL, indexed | `compute_due_at(created_at, priority)`; set on create; recalculated when `priority` changes (FR-001–FR-004) |
| `is_overdue` | bool, **not stored** | `status in {OPEN, IN_PROGRESS} and now > due_at` (FR-005) |

Migration `0003_sla_due_at`: add `due_at` nullable → backfill every row from `created_at` +
`priority` (FR-011) → make NOT NULL → index. Downgrade drops the index and column.

## SLA policy (code constant, `app/sla.py`)

| Priority | Business days |
| --- | --- |
| HIGH | 1 |
| MEDIUM | 3 |
| LOW | 5 |

- Business days: Monday–Friday. Desk time zone: IST (UTC+05:30).
- Created on Saturday/Sunday → clock starts Monday 00:00 IST.
- "Due today": not overdue, open, and `due_at` ≤ end of the current IST day.

## State and overdue

| Status | Can be overdue? |
| --- | --- |
| OPEN | yes |
| IN_PROGRESS | yes |
| RESOLVED | no |
| CLOSED | no |

Reopening (RESOLVED → IN_PROGRESS) keeps the original `due_at`.

## SlaSummary (response only)

| Field | Meaning |
| --- | --- |
| `open` | tickets with status OPEN or IN_PROGRESS |
| `overdue` | open tickets with `due_at < now` |
| `due_today` | open, not overdue, `due_at` ≤ end of today (IST) |
| `overdue_by_priority` | `{HIGH, MEDIUM, LOW}` counts of overdue |

All counts are limited to the tickets the caller may see (employee: own; agent: all).
