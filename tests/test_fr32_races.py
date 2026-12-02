"""FR-32 / FR-29 / FR-31 / AD-3 (Story 5.5, part 2): Seat requests and Whole-sauna requests never interleave, under
parallel requests through the real API.

The group-C races of the catalogue, each 100 rounds (`ROUNDS`) against the session backend with the clock at `BEFORE`
(before the 12-hour Seat Cutoff of Windows 1 and 2). Every round starts from `clear(pg)` and its own setup: setup Seats
are raw rows (`fill`), and only the Bookings a race gives up or moves are paid through the API and opened (`opened`),
so they have a payment, a grant and a price. After each round, `assert_invariants` (INV-1 to INV-5, `placement(wid)`
equal to the brute force, Seats left) holds for every Window involved, the Placement is one of the allowed end states
(`seats_of`, None = booked whole), the stored counters equal the rows, and every loser is `409` with exactly the
allowed code. C1 (two payments for one pair) is in `test_fr29_whole_booking.py`; the cross-Window opposite Seat moves
are the two opposite-move races in `test_fr26_move.py`, which assert the invariants in both Windows.

- C2: at `[7,10,12,0]`, 1 Seat against Lumo whole: exactly one wins.
- C3: at `[7,10,2,0]`, both Seats of a Booking given up for a Voucher against Kajo whole: Kajo only if the give-up went
  first; never booked whole over a Sauna holding Seats.
- C4: at `[7,10,12,4]`, two Bookings give up 3 Seats each: always `[7,10,10,0]` and two Vouchers of NOK 750.
- C5: a seeded mix of Seat bookings, give-ups and Whole-sauna bookings on one Window; invariants from inside each
  worker right after its response, and at the end. The round number is the seed.
- Cross-Window: a Seat move from Window 1 to Window 2 against Kajo whole in Window 2.

Mutation outcome (2026-12-01): under `BP_TEST_MUTATE=nolock+noverify` C4 and C5 fail (the stored `booked` counter drifts
from the rows); under `nolock` C4 and C5 fail with `500 internal_error` (with the verify trigger still on, the drift is
refused inside the request); under `nocheck` all pass, as expected: every service locks the Windows and re-checks before
writing, so `booked_within_capacity` is not reachable by a race. C2, C3 and the cross-Window race pass under all three.
C2 has two guards that each stop it alone: the Window lock, and, without it, the row lock on `windows` taken by the
trigger's `UPDATE` (the second request waits, then `whole_bookable` refuses Lumo or `booked_within_capacity` refuses the
Seat). Under `nolock+nocheck` (both off) C2 fails in round 0: both requests get 201. C3 and the cross-Window race still
pass there: they check only allowed end states, and no single guard removal can break those (a give-up only frees Seats;
a move that loses to Kajo still fits), so they prove the end state, not the guard.
"""

from __future__ import annotations

import random

import psycopg

from conftest import clear, state
from placement import assert_invariants, seats_of
from test_fr10_through_the_api import guests, parallel
from test_fr25_manage_link import rows
from test_fr26_move import before_cutoff, fill, move, opened  # noqa: F401
from test_fr27_voucher_for_seats import give_up
from test_fr29_whole_booking import KAJO, LUMO, book_whole

ROUNDS = 100  # FR-11 repetitions


def error(r) -> str:
    return r.json()["detail"]["error"]


def check_window(pg, wid: int, r: int, *allowed) -> list[int | None]:
    """INV-1..5 and Seats left in Window `wid`, stored counters equal to the rows, and (when given) the Placement is one
    of the `allowed` end states. Returns the Placement as `seats_of`."""
    got = seats_of(assert_invariants(pg, wid))
    s = state(pg, wid)
    assert (s["cap"], s["booked"], s["held"]) == (s["real_cap"], s["real_booked"], s["real_held"]), (r, wid, s)
    assert s["left"] >= 0, (r, wid, s)
    if allowed:
        assert got in allowed, (r, wid, got, allowed)
    return got


def close(*clients) -> None:
    for c in clients:
        c.close()


# ------------------------------------------------------------------ C2


def test_c2_one_seat_against_lumo_whole_exactly_one_wins(before_cutoff, pg):
    """C2: at [7,10,12,0] (29 booked), 1 Seat against Lumo whole. Either the Seat wins ([7,10,12,1], Lumo
    `sauna_unavailable`) or Lumo wins ([7,10,12,None], the Seat `no_seat_free`)."""
    for r in range(ROUNDS):
        clear(pg)
        fill(pg, 1, 29)
        ca, cb = guests(before_cutoff, 2)
        a, b = parallel([lambda: ca.book(1, 1), lambda: book_whole(cb, 1, LUMO)])
        close(ca, cb)
        if a.status_code == 201:
            assert b.status_code == 409 and error(b) == "sauna_unavailable", (r, b.text)
            check_window(pg, 1, r, [7, 10, 12, 1])
        else:
            assert b.status_code == 201, (r, a.text, b.text)
            assert a.status_code == 409 and error(a) == "no_seat_free", (r, a.text)
            check_window(pg, 1, r, [7, 10, 12, None])


# ------------------------------------------------------------------ C3


def test_c3_seats_given_up_against_kajo_whole(before_cutoff, pg):
    """C3: at [7,10,2,0] (19 booked, 2 of them one opened Booking), both Seats given up for a Voucher against Kajo
    whole. The give-up always wins; Kajo is booked only when the give-up went first ([7,10,None,0]), else it is
    `sauna_unavailable` ([7,10,0,0]). Never a Whole-sauna row on a Sauna holding Seats (INV-3)."""
    for r in range(ROUNDS):
        clear(pg)
        holder, group = guests(before_cutoff, 2)
        ref, _ = opened(holder, 1, 2)
        fill(pg, 1, 17)
        a, b = parallel([lambda: give_up(holder, ref, 2), lambda: book_whole(group, 1, KAJO)])
        close(holder, group)
        assert a.status_code == 200, (r, a.text)
        if b.status_code == 201:
            check_window(pg, 1, r, [7, 10, None, 0])
        else:
            assert b.status_code == 409 and error(b) == "sauna_unavailable", (r, b.text)
            check_window(pg, 1, r, [7, 10, 0, 0])
        assert rows(pg, "SELECT count(*) FROM vouchers") == [(1,)], r


# ------------------------------------------------------------------ C4


def test_c4_two_bookings_give_up_three_seats_each(before_cutoff, pg):
    """C4: at [7,10,12,4] (33 booked, two opened 3-Seat Bookings), both give up their 3 Seats at once: both 200,
    always [7,10,10,0], and exactly two Vouchers, each worth the NOK 750 paid for its 3 Seats."""
    for r in range(ROUNDS):
        clear(pg)
        ca, cb = guests(before_cutoff, 2)
        ra, _ = opened(ca, 1, 3)
        rb, _ = opened(cb, 1, 3)
        fill(pg, 1, 27)
        a, b = parallel([lambda: give_up(ca, ra, 3), lambda: give_up(cb, rb, 3)])
        close(ca, cb)
        assert (a.status_code, b.status_code) == (200, 200), (r, a.text, b.text)
        check_window(pg, 1, r, [7, 10, 10, 0])
        assert rows(pg, "SELECT value_ore, balance_ore FROM vouchers ORDER BY id") == [(75000, 75000)] * 2, r


# ------------------------------------------------------------------ C5


def test_c5_a_mix_of_seat_bookings_give_ups_and_whole_sauna_bookings(before_cutoff, pg, database):
    """C5: a seeded mix on Window 1 (raw fill 15-30 plus two opened 2-Seat Bookings): two Seat bookings of 1-3 Seats,
    two give-ups (1 or 2 Seats), Kajo whole and Lumo whole, all at once. Each answer is 200/201 or `409` with the
    code its kind allows; each worker asserts the invariants on its own connection right after its response, and
    they hold at the end. Seats are conserved: the end equals the start plus the Seats booked minus those given up."""
    for r in range(ROUNDS):
        rnd = random.Random(r)
        clear(pg)
        holders = guests(before_cutoff, 2)
        refs = [opened(c, 1, 2)[0] for c in holders]
        start = rnd.randint(15, 30)
        fill(pg, 1, start)
        bookers = guests(before_cutoff, 2)
        groups = guests(before_cutoff, 2)
        sizes = [rnd.randint(1, 3) for _ in bookers]
        gives = [rnd.randint(1, 2) for _ in holders]
        conns = [psycopg.connect(database) for _ in range(6)]

        def checked(conn, fn, label):
            def go():
                res = fn()
                try:
                    assert_invariants(conn, 1)  # one snapshot while other requests may still be in flight
                except AssertionError as e:
                    raise AssertionError((r, label)) from e
                return res

            return go

        fns = (
            [lambda c=c, n=n: c.book(1, n) for c, n in zip(bookers, sizes, strict=True)]
            + [lambda c=c, ref=ref, n=n: give_up(c, ref, n) for c, ref, n in zip(holders, refs, gives, strict=True)]
            + [lambda: book_whole(groups[0], 1, KAJO), lambda: book_whole(groups[1], 1, LUMO)]
        )
        try:
            labels = [f"book {n}" for n in sizes] + [f"give up {n}" for n in gives] + ["Kajo whole", "Lumo whole"]
            res = parallel([checked(conn, fn, label) for conn, fn, label in zip(conns, fns, labels, strict=True)])
        finally:
            close(*holders, *bookers, *groups, *conns)
        seat_res, give_res, whole_res = res[:2], res[2:4], res[4:]
        for x in seat_res:
            assert x.status_code == 201 or (x.status_code == 409 and error(x) == "no_seat_free"), (r, x.text)
        for x in give_res:
            assert x.status_code == 200, (r, x.text)
        for x in whole_res:
            assert x.status_code == 201 or (x.status_code == 409 and error(x) == "sauna_unavailable"), (r, x.text)
        got = check_window(pg, 1, r)
        booked = start + 4 + sum(n for n, x in zip(sizes, seat_res, strict=True) if x.status_code == 201) - sum(gives)
        assert state(pg, 1)["real_booked"] == booked, (r, got, booked)
        assert (got[2] is None) == (whole_res[0].status_code == 201), (r, got)
        assert (got[3] is None) == (whole_res[1].status_code == 201), (r, got)


# ------------------------------------------------------------------ cross-Window


def test_a_seat_move_into_a_window_races_a_whole_sauna_booking_there(before_cutoff, pg):
    """Cross-Window: Window 1 has an opened 2-Seat Booking, Window 2 16 raw Seats ([7,9,0,0]). The 2 Seats move to
    Window 2 while Kajo is booked whole there. The move always wins; Kajo is booked only if it went first (16 fit the
    17 ahead of it, 18 do not): [7,10,None,1], else `sauna_unavailable` and [7,10,1,0]. The 18 Seats are kept, and
    the invariants hold in both Windows."""
    for r in range(ROUNDS):
        clear(pg)
        mover, group = guests(before_cutoff, 2)
        ref, _ = opened(mover, 1, 2)
        fill(pg, 2, 16)
        a, b = parallel([lambda: move(mover, ref, 2, 2), lambda: book_whole(group, 2, KAJO)])
        close(mover, group)
        assert a.status_code == 200, (r, a.text)
        if b.status_code == 201:
            check_window(pg, 2, r, [7, 10, None, 1])
        else:
            assert b.status_code == 409 and error(b) == "sauna_unavailable", (r, b.text)
            check_window(pg, 2, r, [7, 10, 1, 0])
        check_window(pg, 1, r, [0, 0, 0, 0])
        assert state(pg, 1)["real_booked"] + state(pg, 2)["real_booked"] == 18, r
