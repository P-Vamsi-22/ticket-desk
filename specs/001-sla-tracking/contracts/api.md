# API Contract: SLA Tracking

All endpoints below require `Authorization: Bearer <token>`; missing/invalid token → 401 Problem
Details. Datetimes are ISO 8601 in UTC with a `Z` suffix.

## Changed: ticket responses (`GET /tickets`, `GET /tickets/{id}`, `POST /tickets`, `PATCH /tickets/{id}`)

`TicketOut` gains:

```json
{
  "id": 7,
  "priority": "HIGH",
  "status": "OPEN",
  "created_at": "2026-11-27T04:30:00Z",
  "due_at": "2026-11-30T04:30:00Z",
  "is_overdue": true
}
```

- `POST /tickets`: `due_at` is set by the server; a `due_at` sent by the client is ignored.
- `PATCH /tickets/{id}` with a new `priority`: `due_at` is recalculated from `created_at`.

## Changed: `GET /tickets?overdue=true`

Optional boolean query `overdue`. `true` → only open tickets with `due_at < now`. Combines with
`status`, `priority`, `page`, `size`. Invalid value → 422. Employees still see only their own.

## New: `GET /dashboard/sla`

200:

```json
{
  "open": 4,
  "overdue": 2,
  "due_today": 1,
  "overdue_by_priority": { "HIGH": 1, "MEDIUM": 0, "LOW": 1 }
}
```

Scope: employee → own tickets; agent → all. No token → 401.
