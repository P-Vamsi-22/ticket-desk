# Feature Specification: SLA Tracking

**Feature Branch**: `001-sla-tracking`

**Created**: 2026-11-30

**Status**: Draft

**Input**: User description: "Add SLA tracking: due date by priority, overdue flag, dashboard counts"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - See each ticket's due date and whether it is overdue (Priority: P1)

An agent working the queue (or an employee checking their own tickets) sees, for every ticket,
the date and time it is due under the SLA and a clear "Overdue" marker when that time has passed
and the ticket is still open. The due date follows the ticket's priority and skips weekends.

**Why this priority**: The due date and the overdue flag are the core of SLA tracking; the
dashboard (Story 2) only counts them. On its own this already tells agents what to work on first.

**Independent Test**: Create tickets of each priority at known times, open the ticket list and a
ticket's detail page, and check that each shows the expected due date and the overdue marker.

**Acceptance Scenarios**:

1. **Given** a HIGH ticket created on Wednesday at 10:00, **When** anyone allowed to see it opens
   it, **Then** it shows due Thursday 10:00.
2. **Given** a HIGH ticket created on Friday at 10:00, **When** it is viewed, **Then** it shows due
   Monday 10:00 (Saturday and Sunday are skipped).
3. **Given** a MEDIUM ticket created on Thursday at 15:00, **When** it is viewed, **Then** it shows
   due the following Tuesday 15:00 (3 business days).
4. **Given** a LOW ticket created on Monday at 09:00, **When** it is viewed, **Then** it shows due
   the following Monday 09:00 (5 business days).
5. **Given** a ticket created on Saturday at 14:00 with priority HIGH, **When** it is viewed,
   **Then** the clock starts Monday 00:00 and it shows due Tuesday 00:00.
6. **Given** an OPEN or IN_PROGRESS ticket whose due time is in the past, **When** it is viewed,
   **Then** it is marked "Overdue".
7. **Given** a RESOLVED or CLOSED ticket whose due time is in the past, **When** it is viewed,
   **Then** it is not marked overdue.
8. **Given** a ticket whose priority is changed, **When** it is viewed, **Then** its due date is
   recalculated from its creation time using the new priority.

---

### User Story 2 - Dashboard with SLA counts (Priority: P2)

A user opens a dashboard and sees, at a glance, how many tickets are open, how many are overdue,
how many are due today, and how the overdue tickets split by priority (HIGH / MEDIUM / LOW).

**Why this priority**: Gives the team a daily overview and makes SLA breaches visible without
scanning the list. It depends on Story 1's due dates and overdue flag.

**Independent Test**: With a known set of tickets (some overdue, some due today, some resolved),
open the dashboard and compare every count with the expected numbers.

**Acceptance Scenarios**:

1. **Given** 4 OPEN/IN_PROGRESS tickets (2 overdue: 1 HIGH, 1 LOW; 1 due later today; 1 due next
   week) and 3 RESOLVED/CLOSED tickets, **When** an agent opens the dashboard, **Then** it shows
   Open 4, Overdue 2, Due today 1, Overdue by priority HIGH 1 / MEDIUM 0 / LOW 1.
2. **Given** an employee who owns 2 of those tickets, **When** they open the dashboard, **Then**
   the counts include only their own 2 tickets.
3. **Given** no tickets match a count, **When** the dashboard is shown, **Then** that count shows 0
   (not blank).

---

### User Story 3 - Show only overdue tickets (Priority: P3)

From the ticket list (or by clicking the Overdue count on the dashboard) a user can show only the
overdue tickets.

**Why this priority**: Convenient for working through breaches, but the list and dashboard are
useful without it.

**Independent Test**: Turn on the overdue filter and check that the list contains exactly the
tickets counted as overdue on the dashboard.

**Acceptance Scenarios**:

1. **Given** 2 overdue tickets among 10 visible tickets, **When** the user turns on "Overdue only",
   **Then** exactly those 2 tickets are listed and the total shows 2.
2. **Given** the dashboard shows Overdue 2, **When** the user clicks it, **Then** the ticket list
   opens with "Overdue only" on.

---

### Edge Cases

- Ticket created on a weekend → the SLA clock starts at 00:00 on the next Monday.
- A due time that would land on a weekend never happens, because only business days are added;
  Friday + 1 business day = Monday, same time of day.
- A ticket is due exactly now → it is not overdue yet; it becomes overdue the moment the due time
  has passed.
- Priority changed after creation → due date recalculated from the creation time; the ticket may
  become overdue immediately.
- RESOLVED → IN_PROGRESS (reopened) → it is judged again against its original due date and may be
  overdue at once.
- "Due today" counts open tickets that are not yet overdue and whose due time falls before the end
  of the current day in the desk time zone.
- Users who may not see a ticket (Day 12 rules) never see it in counts or the overdue filter.
- Public holidays are not treated specially (out of scope).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST give every ticket a due date = its creation time plus the SLA for its
  priority: HIGH 1 business day, MEDIUM 3 business days, LOW 5 business days.
- **FR-002**: Business days MUST be Monday to Friday; Saturday and Sunday MUST be skipped when
  adding SLA days. A ticket created on a Saturday or Sunday MUST start its SLA clock at 00:00 on
  the following Monday.
- **FR-003**: All SLA calendar rules (weekday, "today", end of day) MUST use the desk time zone,
  India Standard Time (UTC+05:30).
- **FR-004**: When a ticket's priority changes, its due date MUST be recalculated from its creation
  time with the new priority.
- **FR-005**: A ticket MUST be flagged overdue exactly when its status is OPEN or IN_PROGRESS and
  the current time is later than its due date. RESOLVED and CLOSED tickets MUST never be overdue.
- **FR-006**: The due date and overdue flag MUST be returned with every ticket wherever tickets are
  read (list and detail), computed in one place by the system so all screens agree.
- **FR-007**: The ticket list and ticket detail MUST show the due date and a visible "Overdue"
  marker (not by colour alone) for overdue tickets.
- **FR-008**: System MUST provide dashboard counts: Open (OPEN + IN_PROGRESS), Overdue, Due today,
  and Overdue by priority (HIGH, MEDIUM, LOW).
- **FR-009**: Dashboard counts and the overdue filter MUST respect the existing access rules:
  employees see counts for their own tickets only; agents see all tickets. Unauthenticated
  requests MUST be refused (401).
- **FR-010**: Users MUST be able to list only overdue tickets, and the dashboard's Overdue count
  MUST link to that filtered list.
- **FR-011**: Existing tickets MUST get due dates and overdue flags from their existing creation
  time and priority, with no manual data entry.

### Key Entities *(include if feature involves data)*

- **Ticket** (existing): gains a **due date** (derived from creation time + priority SLA) and an
  **overdue** flag (derived from status, due date and the current time).
- **SLA policy**: the fixed mapping priority → business days (HIGH 1, MEDIUM 3, LOW 5), the
  business-day rule (Mon–Fri) and the desk time zone (IST).
- **Dashboard summary**: the counts Open, Overdue, Due today and Overdue by priority, for the
  tickets the requesting user may see.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For every example in User Story 1 (including Friday and weekend creation), the shown
  due date matches the SLA table exactly — 100% of the specified examples.
- **SC-002**: An agent can see how many tickets are overdue, and open that list, within 2 clicks
  and under 10 seconds from logging in.
- **SC-003**: Dashboard counts always equal the number of matching tickets in the list for the
  same user (0 mismatches across the specified scenarios).
- **SC-004**: No user ever sees a count or an overdue ticket that includes another employee's
  ticket they are not allowed to view (0 leaks in the access-control checks).
- **SC-005**: A ticket shows as overdue no later than the next page load after its due time.

## Assumptions

- SLA windows (HIGH 1 / MEDIUM 3 / LOW 5 business days) and weekend skipping were chosen by the
  product owner (learner) for this mini-project.
- The desk works in India Standard Time; holidays are out of scope for v1.
- The SLA clock does not pause while a ticket waits on the customer (no "paused" status exists).
- Due dates are informational; no emails or notifications are sent when a ticket becomes overdue.
- Login, roles and access rules from Day 12 are reused unchanged.
- "Open" on the dashboard means status OPEN or IN_PROGRESS.
