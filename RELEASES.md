# Release Plan & Backlog

Which requirement lands in which increment.

**Format rule:** entries reference REQ-### and never restate the requirement text. The
requirement is the single source of truth; this file only decides *when*. That way the two
cannot drift apart. Releases and backlog live in one file on purpose - a separate backlog
would be a third overlapping list next to the priority column and the scope note.

**No dates** until effort estimates exist. Order only.

Status: `planned` | `in progress` | `done`

Release membership is explicit. A MUST priority does not itself mean MVP membership.

## R1 - MVP
- Status: planned
**Owner-mandated core scope:** REQ-004, REQ-029, REQ-030
**Enabling forecast dependency scope:** REQ-001, REQ-002, REQ-003, REQ-005, REQ-006, REQ-007, REQ-028
**Owner-approved graphical forecast scope:** REQ-019
- Exact R1 membership: 11 requirements.
- The dependencies are existing supporting requirements mapped for owner-gate review, not new product scope.

## R2 - Vehicle integration and charging follow-up
- Status: planned
**Follow-up scope:** REQ-008..018, REQ-020..022, REQ-024..027
- Exact R2 membership: 18 requirements.
- Combined requirements remain whole; no requirement is split between releases.

## Backlog (not scheduled)
| REQ | Note |
|-----|------|
| REQ-023 | Explicitly unscheduled and not forced into R2; nevertheless binding architecture input for Phases 02 and 04 under DEC-009. |

## Not planned (deliberately)
None.
