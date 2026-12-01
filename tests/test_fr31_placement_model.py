"""FR-31 / AD-26 / AD-31 (Story 5.5 part 1): Placement holds under any sequence of booking actions — the Hypothesis model
test.

One `RuleBasedStateMachine` calls `services` in-process against the real PostgreSQL test database (no HTTP, no threads,
no test-only endpoint). Its rules are every action that changes Placement: the Seat booking, the Whole-sauna booking,
the Seat move of all and of some Seats (a split), the Voucher for some and for all Seats, the Whole-sauna move, the
Whole-sauna cancel with each remedy, and a clock rule, over two Windows, with targets drawn so that every action meets
every other. Seats are cancelled only through the Voucher give-up and Whole-sauna bookings only through their cancel.

Each rule predicts its outcome from a shadow model (the active Bookings with kind, Window, Seats or Sauna, version and
split flag, and the clock) in the service's own refusal order: a success updates the shadow model, a refusal must carry
exactly the predicted code, and any other exception fails the test. After every step the invariants check, for each
Window, INV-1 to INV-5, `placement(wid)` against the brute force and Seats left (`tests/placement.py`); that the store's
active Bookings, Whole-sauna capacity rows and Window counters (`booked`, `seat_capacity`) equal the shadow model's; and
AD-31's ledger: for every Booking with no split, charges minus returns equal `total_ore` while active and 0 once
cancelled with a remedy.

Each example draws its starting clock from `STARTS`: before both Cutoffs, between the 72-hour and the 12-hour Cutoffs,
or past both, each far from every time edge of the Windows (start, Booking deadline, both Cutoffs, horizon, Release
time), so every `default` run meets `cutoff_passed`. Only the clock rule moves it afterwards, in whole hours, so it may
cross a Cutoff (every Change on that Window then is `cutoff_passed`) but never a Window start, a Booking deadline or the
Windows' Release time (it stops at `LAST`). Every Cutoff lies on :00 or :30 and the clock on :50, so the few seconds of real time that pass never decide a
Cutoff.

Settings come from the Hypothesis profile (`tests/conftest.py`: `default`, or `thorough` with `HYPOTHESIS_PROFILE`).
"""

from __future__ import annotations

import datetime as dt
import uuid
from dataclasses import dataclass

import psycopg
import pytest
from hypothesis import settings
from hypothesis import strategies as st
from hypothesis.stateful import RuleBasedStateMachine, initialize, invariant, precondition, rule, \
    run_state_machine_as_test

from booking_platform import config, db
from booking_platform.db import changes as cq
from booking_platform.services import booking, change, manage, sessions, whole
from booking_platform.services.errors import Refused
from conftest import SAUNAS, reset_world, set_clock, win_start
from placement import assert_invariants, open_capacity, whole_bookable

WINDOWS = [1, 2]  # both of `reset_world`'s first two Windows; every target is drawn from them
CAPACITY = {sid: cap for sid, _, cap in SAUNAS}
FILL = sorted(CAPACITY.items())  # (sauna_id, capacity) in Fill order (= Sauna id)
CUTOFF = {"seats": dt.timedelta(hours=12), "whole": dt.timedelta(hours=72)}  # the seeded Settings
STARTS = [
    win_start(0) - dt.timedelta(days=4, minutes=10),  # 2026-11-27 08:50Z: 24 h before the first 72-hour Cutoff
    win_start(0) - dt.timedelta(hours=24, minutes=10),  # 2026-11-30 08:50Z: past both 72-hour, 12 h before a 12-hour one
    win_start(0) - dt.timedelta(hours=8, minutes=10),  # 2026-12-01 00:50Z: past every Cutoff of both Windows
]
LAST = win_start(0) - dt.timedelta(hours=5, minutes=10)  # 2026-12-01 03:50Z: before 06:00 Oslo Release and every start

TEST_URL = ""  # the test database, set by the test before the machine runs
_pg: psycopg.Connection | None = None  # the machine's raw connection, opened in @initialize


@dataclass
class Shadow:
    """One Booking as the model sees it."""
    kind: str  # "seats" or "whole"
    window: int
    seats: int | None  # a Seat booking's Seats
    sauna: int | None  # a Whole-sauna booking's Sauna
    reference: str
    version: int = 0
    split: bool = False


def start_of(wid: int) -> dt.datetime:
    return win_start(wid - 1)


class PlacementModel(RuleBasedStateMachine):
    """The FR-31 model (AD-26)."""

    def __init__(self):
        super().__init__()
        self.active: dict[int, Shadow] = {}
        self.now = STARTS[0]
        self.session_id = 0

    # ------------------------------------------------------------------ setup

    @initialize(start=st.sampled_from(STARTS))
    def reset(self, start):
        global _pg
        if _pg is None or _pg.closed:
            _pg = psycopg.connect(TEST_URL)
        self.now = start
        reset_world(_pg, start)
        self.session_id = sessions.open_session(None)[0].id

    def teardown(self):
        global _pg
        if _pg is not None:
            _pg.close()
            _pg = None

    # ------------------------------------------------------------------ the shadow model's view

    def booked(self, wid: int) -> int:
        return sum(b.seats for b in self.active.values() if b.kind == "seats" and b.window == wid)

    def whole_in(self, wid: int, ignore: int | None = None) -> set[int]:
        return {b.sauna for bid, b in self.active.items() if b.kind == "whole" and b.window == wid and bid != ignore}

    def seats_left(self, wid: int) -> int:
        return open_capacity(FILL, self.whole_in(wid)) - self.booked(wid)

    def bookable(self, wid: int, sid: int, ignore: int | None = None) -> bool:
        """FR-29 (no Blocks, marks or Holds here; no Window has started)."""
        return whole_bookable(FILL, self.whole_in(wid, ignore), self.booked(wid), sid)

    def change_allowed(self, b: Shadow) -> bool:
        return self.now < start_of(b.window) - CUTOFF[b.kind]

    @staticmethod
    def target(b: Shadow, other: int) -> int:
        """The move's target Window: its own (a `same_target` try) for `other == 0`, else the other one."""
        return b.window if other == 0 else next(w for w in WINDOWS if w != b.window)

    def pick(self, kind: str, i: int, min_seats: int = 1) -> tuple[int, Shadow]:
        ids = sorted(bid for bid, b in self.active.items() if b.kind == kind and (kind == "whole" or b.seats >= min_seats))
        bid = ids[i % len(ids)]
        return bid, self.active[bid]

    def has(self, kind: str, min_seats: int = 1) -> bool:
        return any(b.kind == kind and (kind == "whole" or b.seats >= min_seats) for b in self.active.values())

    # ------------------------------------------------------------------ calling the services

    def id_of(self, reference: str) -> int:
        _pg.rollback()
        bid = _pg.execute("SELECT id FROM bookings WHERE reference = %s", (reference,)).fetchone()[0]
        _pg.rollback()
        return bid

    def grant(self, bid: int) -> None:
        """A fresh Manage grant for the machine's session (a grant lasts 30 minutes, and the clock moves in hours)."""
        db.run(lambda c: manage.issue(c, bid, grant_to=self.session_id))

    def call(self, expected: str | None, action):
        """Run the service call; a refusal must be the predicted one, a success must have been predicted. The only
        `change_invalid` the machine predicts is `same_target` (it never asks for more Seats than a Booking has)."""
        try:
            out = action()
        except Refused as e:
            assert e.code == expected, f"refused {e.code} {e.facts}, expected {expected or 'success'}"
            if e.code == "change_invalid":
                assert e.facts.get("reason") == "same_target", e.facts
            return None
        assert expected is None, f"succeeded, expected {expected}"
        return out

    # ------------------------------------------------------------------ rules: bookings

    @rule(wid=st.sampled_from(WINDOWS), seats=st.integers(1, 10))
    def book_seats(self, wid, seats):
        expected = "no_seat_free" if self.seats_left(wid) < seats else None
        out = self.call(expected, lambda: booking.create(self.session_id, wid, seats, "Model Guest", "model@example.com",
                                                         uuid.uuid4()))
        if out is not None:
            ref = out["booking"]["reference"]
            self.active[self.id_of(ref)] = Shadow("seats", wid, seats, None, ref)

    @rule(wid=st.sampled_from(WINDOWS), sid=st.sampled_from(sorted(CAPACITY)))
    def book_whole(self, wid, sid):
        expected = None if self.bookable(wid, sid) else "sauna_unavailable"
        out = self.call(expected, lambda: whole.create(self.session_id, wid, sid, "Model Group", "group@example.com",
                                                       uuid.uuid4()))
        if out is not None:
            ref = out["booking"]["reference"]
            self.active[self.id_of(ref)] = Shadow("whole", wid, None, sid, ref)

    # ------------------------------------------------------------------ rules: Seat Changes (FR-26, FR-27)

    def _move(self, bid: int, b: Shadow, wid: int, seats: int):
        if wid == b.window:
            expected = "change_invalid"  # same_target
        elif not self.change_allowed(b):
            expected = "cutoff_passed"
        elif self.seats_left(wid) < seats:
            expected = "no_seat_free"
        else:
            expected = None
        self.grant(bid)
        out = self.call(expected, lambda: change.move(self.session_id, bid, b.reference, wid, seats, b.version,
                                                      uuid.uuid4()))
        if out is None:
            return
        b.version += 1
        if seats == b.seats:
            b.window = wid
        else:
            b.seats -= seats
            b.split = True
            ref = out["new_booking"]["reference"]
            self.active[self.id_of(ref)] = Shadow("seats", wid, seats, None, ref, split=True)
        assert out["booking"]["version"] == b.version

    @precondition(lambda self: self.has("seats"))
    @rule(i=st.integers(0, 1000), other=st.integers(0, 3))
    def move_all_seats(self, i, other):
        bid, b = self.pick("seats", i)
        self._move(bid, b, self.target(b, other), b.seats)

    @precondition(lambda self: self.has("seats", 2))
    @rule(i=st.integers(0, 1000), other=st.integers(0, 3), part=st.integers(1, 9))
    def move_some_seats(self, i, other, part):
        bid, b = self.pick("seats", i, 2)
        self._move(bid, b, self.target(b, other), 1 + (part - 1) % (b.seats - 1))  # 1 .. seats - 1: a split

    def _voucher(self, bid: int, b: Shadow, seats: int):
        expected = None if self.change_allowed(b) else "cutoff_passed"
        self.grant(bid)
        out = self.call(expected, lambda: change.voucher(self.session_id, bid, b.reference, seats, b.version,
                                                         uuid.uuid4()))
        if out is None:
            return
        b.version += 1
        if seats == b.seats:
            del self.active[bid]
            assert out["booking"]["status"] == "cancelled"
        else:
            b.seats -= seats
        assert out["booking"]["version"] == b.version

    @precondition(lambda self: self.has("seats"))
    @rule(i=st.integers(0, 1000))
    def voucher_for_all_seats(self, i):
        bid, b = self.pick("seats", i)
        self._voucher(bid, b, b.seats)

    @precondition(lambda self: self.has("seats", 2))
    @rule(i=st.integers(0, 1000), part=st.integers(1, 9))
    def voucher_for_some_seats(self, i, part):
        bid, b = self.pick("seats", i, 2)
        self._voucher(bid, b, 1 + (part - 1) % (b.seats - 1))

    # ------------------------------------------------------------------ rules: Whole-sauna Changes (FR-33)

    @precondition(lambda self: self.has("whole"))
    @rule(i=st.integers(0, 1000), other=st.integers(0, 3), own_sauna=st.booleans(),
          sid=st.sampled_from(sorted(CAPACITY)))
    def whole_move(self, i, other, own_sauna, sid):
        bid, b = self.pick("whole", i)
        wid = self.target(b, other)
        if own_sauna:
            sid = b.sauna  # the only target that can succeed: every Sauna has its own price
        if wid == b.window and sid == b.sauna:
            expected = "change_invalid"  # same_target
        elif not self.change_allowed(b):
            expected = "cutoff_passed"
        elif not self.bookable(wid, sid, ignore=bid):
            expected = "sauna_unavailable"
        elif sid != b.sauna:
            expected = "price_differs"
        else:
            expected = None
        self.grant(bid)
        out = self.call(expected, lambda: change.whole_move(self.session_id, bid, b.reference, wid, sid, b.version,
                                                            uuid.uuid4()))
        if out is None:
            return
        b.version += 1
        b.window, b.sauna = wid, sid
        assert out["booking"]["version"] == b.version

    @precondition(lambda self: self.has("whole"))
    @rule(i=st.integers(0, 1000), remedy=st.sampled_from(["refund", "voucher"]))
    def whole_cancel(self, i, remedy):
        bid, b = self.pick("whole", i)
        expected = None if self.change_allowed(b) else "cutoff_passed"
        self.grant(bid)
        out = self.call(expected, lambda: change.whole_cancel(self.session_id, bid, b.reference, remedy, b.version,
                                                              uuid.uuid4()))
        if out is None:
            return
        del self.active[bid]
        assert out["booking"]["status"] == "cancelled" and out["booking"]["cancel_remedy"] == remedy

    # ------------------------------------------------------------------ rule: the clock

    @precondition(lambda self: self.now + dt.timedelta(hours=1) <= LAST)
    @rule(hours=st.integers(1, 12))
    def advance_clock(self, hours):
        self.now = min(self.now + dt.timedelta(hours=hours), LAST)
        _pg.rollback()
        set_clock(_pg, self.now)

    # ------------------------------------------------------------------ invariants

    @invariant()
    def placement_holds(self):
        for wid in WINDOWS:
            assert_invariants(_pg, wid)  # INV-1..INV-5, placement(wid) == brute force, Seats left

    @invariant()
    def store_equals_model(self):
        _pg.rollback()
        try:
            rows = _pg.execute("SELECT id, kind, window_id, seats, sauna_id, version FROM bookings "
                               "WHERE status = 'active'").fetchall()
            capacity_rows = _pg.execute("SELECT booking_id, window_id, sauna_id FROM whole_bookings").fetchall()
            seats_per_window = dict(_pg.execute("SELECT window_id, SUM(seats)::int FROM bookings WHERE kind = 'seats' "
                                                "AND status = 'active' GROUP BY window_id").fetchall())
            # the Window row's stored counters, kept by the store's triggers (AD-2)
            counters = {w: (booked, cap) for w, booked, cap in _pg.execute(
                "SELECT id, booked, seat_capacity FROM windows WHERE id = ANY(%s)", (WINDOWS,))}
        finally:
            _pg.rollback()
        assert {r[0]: r[1:] for r in rows} == {
            bid: (b.kind, b.window, b.seats, b.sauna, b.version) for bid, b in self.active.items()}
        assert sorted(capacity_rows) == sorted(
            (bid, b.window, b.sauna) for bid, b in self.active.items() if b.kind == "whole")
        for wid in WINDOWS:
            assert seats_per_window.get(wid, 0) == self.booked(wid)
            assert counters[wid] == (self.booked(wid), open_capacity(FILL, self.whole_in(wid))), (wid, counters[wid])

    @invariant()
    def ledger_adds_up(self):
        _pg.rollback()
        try:
            rows = _pg.execute(
                "SELECT b.id, b.status, b.cancel_remedy, b.total_ore, COALESCE(SUM(CASE WHEN p.direction = 'charge' "
                "THEN p.amount_ore ELSE -p.amount_ore END), 0)::bigint FROM bookings b "
                "LEFT JOIN payments p ON p.booking_id = b.id GROUP BY b.id").fetchall()
            split = {bid: cq.has_split(_pg, bid) for bid, *_ in rows}
        finally:
            _pg.rollback()
        for bid, status, remedy, total, net in rows:
            model_split = self.active[bid].split if bid in self.active else None
            if model_split is not None:
                assert split[bid] == model_split, (bid, split[bid], model_split)
            if split[bid]:
                continue  # a split shares its funding later (AD-31, Deferred)
            if status == "active":
                assert net == total, (bid, net, total)
            else:
                assert remedy is not None and net == 0, (bid, status, remedy, net)


@pytest.fixture
def pool(database):
    """The `services` pool on the test database; the model test needs no backend (AD-26)."""
    db.open_pool(database, max_size=2)
    yield
    db.close_pool()


def test_placement_model(database, pool):
    global TEST_URL
    TEST_URL = database
    # In-process calls never run for an HTTP request, so `config.switches()` (payment, force_conflict) is never read:
    # every test switch reads as off, whatever the local switch file says (AD-14, AD-26).
    assert config.in_request.get() is False
    run_state_machine_as_test(PlacementModel, settings=settings())
