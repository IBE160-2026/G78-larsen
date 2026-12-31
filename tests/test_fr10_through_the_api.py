"""FR-10, FR-11, FR-12 against the real stack: real HTTP, the real API process, the real connection pool and PostgreSQL.

Parallel requests are real threads sending real HTTP requests. Every response must be a definite answer
(200/201 or 409): a 5xx would be a deadlock or error that leaked out (FR-14).

The last-Seat race is in `test_fr11_last_seat_race.py` and the all-or-nothing cases A6 and A7 in
`test_fr12_all_or_nothing.py` (Story 1.6); the helpers here are shared with them.
"""

from __future__ import annotations

import datetime as dt
import random
import threading
from concurrent.futures import ThreadPoolExecutor

import psycopg

from client import admin_client, api_client
from conftest import EARLY, clear, raw_whole, set_clock, state, win_start


def parallel(fns):
    """Start all calls at (nearly) the same moment and return their results in order."""
    barrier = threading.Barrier(len(fns))

    def go(fn):
        barrier.wait()
        return fn()

    with ThreadPoolExecutor(len(fns)) as ex:
        return [f.result() for f in [ex.submit(go, fn) for fn in fns]]


def book(c, seats, wid=1):
    """A Booking by the session of client `c` (each former `session_id` is now a client with its own session)."""
    return c.book(wid, seats)


def hold(c, seats, wid=1):
    return c.post("/api/holds", json=dict(window_id=wid, seats=seats))


def guests(base, n):
    """n clients, each with its own session, made before any barrier."""
    return [api_client(base) for _ in range(n)]


def fill(api, n, wid=1):
    """Book n Seats in Bookings of at most 10."""
    todo = n
    while todo:
        part = min(10, todo)
        assert api.book(wid, part).status_code == 201
        todo -= part


def left(api, wid=1):
    return api.get(f"/api/windows/{wid}").json()["seats_left"]


def test_seats_left_is_capacity_at_start(api):
    assert left(api) == 44


def test_parallel_requests_never_book_more_than_is_left(api, world, pg):
    """FR-10 bullet 1: many requests together ask for more than is left; the Seats accepted never exceed it."""
    for r in range(20):
        clear(pg)
        cs = guests(world, 12)
        res = parallel([lambda c=c: book(c, 5) for c in cs])  # 60 Seats asked, 44 exist
        for c in cs:
            c.close()
        odd = [x.text for x in res if x.status_code not in (201, 409)]
        assert not odd, f"round {r}: {odd}"
        accepted = sum(5 for x in res if x.status_code == 201)
        assert accepted == 40, f"round {r}: accepted {accepted}"  # eight fit, a ninth would make 45
        assert all(x.json()["detail"]["error"] == "no_seat_free" for x in res if x.status_code == 409)
        s = state(pg)
        assert s["booked"] == s["real_booked"] == accepted and s["left"] == 44 - accepted >= 0


def test_two_guests_holding_the_last_seat_one_hold_succeeds(api, world, pg):
    """FR-35 / CT-1."""
    for r in range(50):
        clear(pg)
        fill(api, 43)
        ca, cb = guests(world, 2)
        a, b = parallel([lambda: hold(ca, 1), lambda: hold(cb, 1)])
        ca.close(), cb.close()
        assert sorted([a.status_code, b.status_code]) == [200, 409], (r, a.text, b.text)
        assert left(api) == 0 and state(pg)["real_held"] == 1


def test_late_payment_races_another_guests_hold_for_the_last_seat(api, world, pg):
    """FR-36: a payment after its Hold expired, in parallel with another Guest's Hold for the same last Seat:
    exactly one of them gets the Seat."""
    for r in range(50):
        clear(pg)
        set_clock(pg, EARLY)
        fill(api, 43)
        ca, cb = guests(world, 2)
        assert hold(ca, 1).status_code == 200  # A holds the last Seat
        set_clock(pg, EARLY + dt.timedelta(minutes=11))  # A's Hold has expired; no cleanup has run
        assert left(api) == 1
        pay, other = parallel([lambda: book(ca, 1), lambda: hold(cb, 1)])
        ca.close(), cb.close()
        won = sorted([pay.status_code in (200, 201), other.status_code in (200, 201)])
        assert won == [False, True], (r, pay.text, other.text)
        s = state(pg)
        assert s["real_booked"] + s["real_held"] == 44 and s["left"] == 0, s


def test_a_hold_expires_without_any_cleanup(api, world, pg):
    """FR-35: after expiry, other Guests can book those Seats, and Seats left shows them again."""
    for k in range(4):
        n = 10 if k < 3 else 14
        if n <= 10:
            with api_client(world) as h:
                assert h.post("/api/holds", json=dict(window_id=1, seats=n)).status_code == 200
        else:  # above the API's 10 Seats: a raw Hold of the same length (AD-21)
            pg.execute(
                "INSERT INTO holds (window_id, seats, session_id, created_at, expires_at) "
                "SELECT 1, %s, NULL, n, n + interval '10 minutes' FROM (SELECT app_now() AS n) x",
                (n,),
            )
            pg.commit()
    assert left(api) == 0
    assert api.book(1, 1).status_code == 409
    set_clock(pg, EARLY + dt.timedelta(minutes=10, seconds=5))
    assert left(api) == 44
    assert pg.execute("SELECT count(*) FROM holds").fetchone()[0] == 4  # the rows are still there
    pg.rollback()
    fill(api, 44)  # 44 Seats in Bookings of at most 10, each a 201 (AD-21)


class _Raw:
    """The status of a write that went around the API, in the place of a response."""

    def __init__(self, status_code: int):
        self.status_code = status_code


def _raw_whole_status(dsn: str, wid: int, sid: int) -> int:
    """`raw_whole` on a connection of its own: 201 when the store took it, 409 when the store refused it (FR-29's
    `whole_bookable`, the capacity CHECK or the `(window_id, sauna_id)` key), and 409 too when the store gave it up
    in a deadlock or serialization failure with a concurrent raw write (no retry here, unlike `db.run`)."""
    with psycopg.connect(dsn) as c:
        try:
            raw_whole(c, wid, sid)
            return 201
        except (
            psycopg.errors.CheckViolation,
            psycopg.errors.UniqueViolation,
            psycopg.errors.DeadlockDetected,
            psycopg.errors.SerializationFailure,
        ):
            return 409


def test_mixed_load_keeps_every_window_consistent(api, world, pg, database):
    """A random mix of Seat bookings, Holds, Whole-sauna bookings, Blocks, marks and a moving clock, sent in
    parallel over HTTP. No 5xx, and after every round the store's numbers equal the numbers derived from the rows.
    A monitor reads in a repeatable-read snapshot throughout and must never see a Window over capacity."""
    clear(pg)
    dsn = database
    bad_snapshots: list = []
    looks = [0]
    crashed: list = []
    stop = threading.Event()

    def monitor():
        try:
            with psycopg.connect(dsn) as mc:
                mc.isolation_level = psycopg.IsolationLevel.REPEATABLE_READ
                while not stop.is_set():
                    rows = mc.execute(
                        "SELECT id, window_booked_seats(id), window_open_capacity(id) FROM windows"
                    ).fetchall()
                    mc.rollback()
                    looks[0] += 1
                    bad_snapshots.extend((wid, bk, cap) for wid, bk, cap in rows if bk > cap)
        except Exception as e:  # noqa - a dead monitor must fail the test, not pass it silently
            crashed.append(e)

    mt = threading.Thread(target=monitor)
    mt.start()
    statuses: list[int] = []
    lock = threading.Lock()

    # Every former session_id ("w<i>-<0..3>") is a client with its own session, and the Administrator calls use
    # an Administrator session. They are made before the threads start; the Administrators sign in at the start of
    # their own round, since the clock moves 20 minutes between rounds and a sign-in lasts 2 (AD-8).
    guests_of = {i: [api_client(world) for _ in range(4)] for i in range(32)}
    admin_of = {}

    def one(i):
        r = random.Random(i)
        a = admin_of[i]
        for _ in range(25):
            w = r.randint(1, 3)
            kind = r.choice(["book", "book", "hold", "hold", "whole", "block", "unmark", "mark", "lift", "cancel"])
            c = guests_of[i][r.randint(0, 3)]
            if kind == "book":
                x = c.book(w, r.randint(1, 6))
            elif kind == "hold":
                x = c.post("/api/holds", json=dict(window_id=w, seats=r.randint(1, 6)))
            elif kind == "cancel":
                x = c.delete("/api/holds", params=dict(window_id=w))
            elif kind == "whole":
                # the slice's endpoint is gone (Story 5.1): a paired raw Whole-sauna booking on this thread's own
                # connection (AD-21, AD-23); a store refusal counts as the 409 the endpoint answered
                x = _Raw(_raw_whole_status(dsn, w, r.randint(1, 4)))
            elif kind == "block":
                st = win_start(r.randint(0, 2))
                x = a.post(
                    "/api/admin/blocks",
                    json=dict(
                        sauna_id=r.randint(1, 4), start=st.isoformat(), end=(st + dt.timedelta(minutes=90)).isoformat()
                    ),
                )
            elif kind == "lift":
                x = a.delete(f"/api/admin/blocks/{r.randint(1, 30)}")
            elif kind == "mark":
                x = a.post("/api/admin/marks", json=dict(window_id=w, sauna_id=r.randint(1, 4)))
            else:
                x = a.delete("/api/admin/marks", params=dict(window_id=w, sauna_id=r.randint(1, 4)))
            with lock:
                statuses.append(x.status_code)

    try:
        for rnd_i in range(4):
            admin_of.update({i: admin_client(world, pg) for i in range(rnd_i * 8, rnd_i * 8 + 8)})
            with ThreadPoolExecutor(8) as ex:
                list(ex.map(one, range(rnd_i * 8, rnd_i * 8 + 8)))
            set_clock(pg, EARLY + dt.timedelta(minutes=20 * (rnd_i + 1)))
            for wid in (1, 2, 3):
                s = state(pg, wid)
                assert s["booked"] == s["real_booked"], (wid, s)
                assert s["held"] >= s["real_held"], (wid, s)
                assert s["booked"] + s["held"] <= s["cap"], (wid, s)
                assert s["left"] >= 0, (wid, s)
    finally:
        stop.set()
        mt.join()
        for c in [*admin_of.values(), *(g for cs in guests_of.values() for g in cs)]:
            c.close()
    bad = sorted({c for c in statuses if c >= 500 or c not in (200, 201, 409, 404, 422)})
    assert not bad, f"unexpected statuses: {bad}"
    assert not crashed, crashed
    assert looks[0] > 20, f"the monitor only looked {looks[0]} times"
    assert not bad_snapshots, bad_snapshots[:5]
    assert 201 in statuses and 409 in statuses  # the load really did both accept and refuse
