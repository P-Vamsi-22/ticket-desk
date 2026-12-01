# Ticket Desk – UI design plan

Made with the `frontend-design` skill (`.claude/skills/frontend-design/SKILL.md`).
Read this before changing how the UI looks.

## Brief

- **Subject:** an internal support desk. Employees raise tickets; support agents work them
  against an SLA clock (business days, IST).
- **Audience:** agents scanning a queue many times a day, and employees checking on their own
  requests.
- **Primary job:** show what is overdue and what is due next, so an agent knows what to pick up.
- **The one bold element:** the *due line* on the dashboard – open tickets placed on a strip of
  business days (Overdue · Today · next working days · Later), with the weekend drawn as a
  narrow hatched gap because the SLA clock does not run then. Everything else stays quiet.

## Tokens

| Name | Light | Dark | Use |
| --- | --- | --- | --- |
| Paper | `#F6F7F5` | `#121A1F` | page background (cool, not cream) |
| Sheet | `#FFFFFF` | `#19232A` | tables, panels, inputs |
| Ink | `#17202A` | `#E4EAEC` | text |
| Graphite | `#56616C` | `#9AA7B0` | secondary text |
| Rule | `#D7DCDD` | `#2C3A42` | borders and dividers |
| Desk teal | `#1F6F68` | `#5FB8AD` | actions, links, current page |
| Stamp red | `#B42318` | `#F2877E` | overdue only |
| Amber | `#8A5A00` | `#E3B05C` | due today |

- **Type:** Atkinson Hyperlegible Next (one family, self-hosted from npm). Designed for
  legibility, with clearly different digits – right for dates and counts read at a glance.
  Tabular numerals for every date and count. Scale: 13 / 15 (body) / 18 / 22 / 30.
- **Shape:** 6px radius on controls, 10px on the two panels, no drop shadows. Grouping comes
  from rules and space, not boxes.

## Layout

```
┌ Ticket Desk   Dashboard   Tickets                 [New ticket]  Name · Log out ┐
├───────────────────────────────────────────────────────────────────────────────┤
│ Dashboard                                                        Refresh       │
│ 4 overdue   7 open   1 due today         (quiet figures, Overdue links)       │
│                                                                                │
│ Due line                                                                       │
│ Overdue │ Today Tue 1 │ Wed 2 │ Thu 3 │ Fri 4 │▒▒│ Mon 7 │ Later              │
│ #14 …   │ #9 …        │       │ #3 …  │       │▒▒│       │ #2 …               │
│                                                                                │
│ High 1 business day · Medium 3 · Low 5. Weekends not counted. Times in IST.   │
└───────────────────────────────────────────────────────────────────────────────┘
```

Content is left-aligned, max width 1200px. Top bar instead of a dark sidebar (more room for the
table, and not the default admin template).

## Principles

1. Time is the organising axis: due dates are always visible and say "overdue by 3 days" /
   "due in 5 h", not just a timestamp.
2. Red means overdue and nothing else. Amber means due today. Everything else is ink and teal.
3. Priority is shown as a 3-step signal mark plus the word – never colour alone.
4. Sentence case everywhere; no all-caps labels, no arrows appended to links, no "·" meta strings.
5. People are named ("Raised by you", "Grace Lovelace"), never "user #3".
6. Quality floor: works at 390px, visible keyboard focus, `prefers-reduced-motion` respected,
   light and dark schemes, WCAG AA contrast.

## What I changed after reviewing the first plan

- First idea kept the dark sidebar and three stat cards – that is the generic admin kit, so the
  sidebar became a top bar and the counts became one quiet row of figures.
- First accent was indigo (the previous UI) – swapped for a desk teal so red/amber stay the only
  loud colours.
