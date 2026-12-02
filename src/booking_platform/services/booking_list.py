"""The Administrator's Booking list for one Venue date (FR-16, FR-21, AD-4, AD-5): `GET /api/admin/bookings`.

`ensure_generated()` runs first (the only write); then one `db.run` of SELECTs reads `today`, every Window of the date
(bookable or not, past dates and dates after the horizon included) and its Bookings, active and cancelled, each with its
`status` and its Change history (`services.history`, FR-16), and each Window's Placement from the SQL `placement()`
as given (FR-31, AD-25: only `/api/admin/` carries it). No Window is locked. A Booking due for retention reads
with the anonymised name and email (`db.booking_list`); nothing is written for it.
"""

from __future__ import annotations

import datetime as dt
from zoneinfo import ZoneInfo

from .. import db
from ..db import booking_list as q
from ..db import windows as wq
from . import history
from .windows import ensure_generated


def day(date: dt.date | None = None) -> dict:
    """`{"today", "date", "windows"}`: without a date, the Venue date of app_now(). Each Window has `id`, `start`,
    `end` (Venue time), `seat_capacity`, `seats_booked`, `seats_left` and `bookings` (oldest first, each with `kind`,
    `seats` (null for a Whole-sauna booking), `sauna` (`{id, name}` for a Whole-sauna booking, else null), `status`,
    `cancelled_at`, `cancel_cause`, `cancel_remedy` (null while active) and `history`), and `placement`: one entry per
    Sauna in Fill order, `{sauna: {id, name}, capacity, state, seats, reference}` (`state` `open`, `whole`, `blocked`
    or `marked`; `reference` the Whole-sauna booking's when `whole`, else null)."""
    ensure_generated()

    def work(c):
        today, _, _, tz_name = wq.horizon(c)
        tz = ZoneInfo(tz_name)
        chosen = today if date is None else date
        rows = q.bookings_on(c, chosen)
        changes = history.of_bookings(c, [r[0] for r in rows], tz)
        per_window: dict[int, list[dict]] = {}
        for (
            bid,
            wid,
            reference,
            name,
            email,
            seats,
            total_ore,
            created_at,
            status,
            cancelled_at,
            cause,
            remedy,
            kind,
            sauna_id,
            sauna_name,
        ) in rows:
            per_window.setdefault(wid, []).append(
                {
                    "reference": reference,
                    "kind": kind,
                    "name": name,
                    "email": email,
                    "seats": seats,
                    "sauna": None if sauna_id is None else {"id": sauna_id, "name": sauna_name},
                    "total_ore": total_ore,
                    "created_at": created_at.astimezone(tz).isoformat(),
                    "status": status,
                    "cancelled_at": None if cancelled_at is None else cancelled_at.astimezone(tz).isoformat(),
                    "cancel_cause": cause,
                    "cancel_remedy": remedy,
                    "history": changes[bid],
                }
            )
        placement: dict[int, list[dict]] = {}
        for wid, sauna_id, sauna_name, capacity, state, seats, reference in q.placement_on(c, chosen):
            placement.setdefault(wid, []).append(
                {
                    "sauna": {"id": sauna_id, "name": sauna_name},
                    "capacity": capacity,
                    "state": state,
                    "seats": seats,
                    "reference": reference,
                }
            )
        windows = [
            {
                "id": wid,
                "start": start.astimezone(tz).isoformat(),
                "end": end.astimezone(tz).isoformat(),
                "seat_capacity": capacity,
                "seats_booked": booked,
                "seats_left": left,
                "bookings": per_window.get(wid, []),
                "placement": placement.get(wid, []),
            }
            for wid, start, end, capacity, booked, left in q.windows_on(c, chosen)
        ]
        return {"today": today.isoformat(), "date": chosen.isoformat(), "windows": windows}

    return db.run(work)
