"""Retro F2 (spec-change-page-hook) in the compose stack, over HTTPS: the rows of the shared Change-step matrix
(useChangeStep) that the FR-25/26/27/33 tests do not reach, on the four Change pages (Move seats, Give up seats, Move
booking, Cancel booking).

- Load fails: a non-404 answer to the Booking read shows the page heading and `MANAGE.loadFailed`, not "This page is
  not available."
- 404 on submit: "This page is not available.", and the key is gone.
- 503 on submit: the refusal Notice takes focus, the key stays, and a second submit sends the same `Idempotency-Key`.
  No answer at all (the POST aborted) keeps the key too.
- Cutoff on submit (`cutoff_passed` with `cutoff_at`): the Cutoff text, no refusal Notice, no step, and no key.
- `booking_cancelled` on submit: Move seats keeps the choices and does not read the Booking again; the three other
  pages clear the choices and read the Booking again with a new key.
- Double click: two clicks on the confirm button in one task send one POST.

The refusals are faked with `page.route(...).fulfill(...)`, as in `test_fr25_manage.py`, so nothing changes in the
store; the double click goes to the real API. Every Booking is on one of two free dates (`day`, `day2`): on each, the
Seat bookings share two Windows, each Private sauna booking (Kajo) has its own Window, and the Move booking target is
the date's first Window, never booked here.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from urllib.parse import urlsplit

import httpx
import pytest
from playwright.sync_api import Page

from . import a11y, trust
from .guest import free_windows, open_session
from .test_fr26_move import _choose as _choose_seats
from .test_fr26_move import _dotted, _norm
from .test_fr27_voucher import _open_manage as _open_seat_manage
from .test_fr33_whole_cancel import _book_whole, _pair
from .test_fr33_whole_cancel import _open_manage as _open_whole_manage
from .test_fr33_whole_move import _choose as _choose_pair

NOT_AVAILABLE = "This page is not available."
LOAD_FAILED = "The booking could not be loaded, please try again."
TRY_AGAIN = "The change could not be completed, please try again."
CUTOFF = "This booking can no longer be changed. Changes are only possible until {} hours before the session starts."


def _envelope(status: int, code: str, **facts) -> dict:
    return dict(status=status, content_type="application/json", body=json.dumps({"detail": {"error": code, **facts}}))


@dataclass(frozen=True)
class Step:
    path: str  # after /manage/{reference}
    heading: str
    post: str  # after /api/manage/{reference}
    action: str  # the key slot draft:change:<reference>:<action>
    whole: bool


MOVE = Step("/move", "Move seats", "/seats/move", "move", False)
VOUCHER = Step("/voucher", "Give up seats", "/seats/voucher", "voucher", False)
MOVE_WHOLE = Step("/move-sauna", "Move booking", "/whole/move", "move", True)
CANCEL = Step("/cancel", "Cancel booking", "/whole/cancel", "cancel", True)
STEPS = [MOVE, VOUCHER, MOVE_WHOLE, CANCEL]
IDS = ["move", "voucher", "move-sauna", "cancel"]


@pytest.fixture(scope="module")
def day(base_url) -> list[dict]:
    """One free date's eight Windows for the whole module."""
    return free_windows(base_url)


@pytest.fixture(scope="module")
def day2(base_url, day) -> list[dict]:
    """A second free date's eight Windows (the latest one without any Booking, other than `day`'s date)."""
    with httpx.Client(base_url=base_url, timeout=30, verify=trust.context()) as c:
        for d in reversed(c.get("/api/windows").json()["dates"][:-3]):  # as `guest.free_windows`
            if d == day[0]["date"]:
                continue
            ws = c.get("/api/windows", params=dict(date=d)).json()["windows"]
            if len(ws) == 8 and all(w["seats_left"] == 44 for w in ws):
                return [dict(w, date=d) for w in ws]
    raise AssertionError("no second date without bookings")


def _slot(page: Page, reference: str, step: Step):
    return page.evaluate(f"() => sessionStorage.getItem('draft:change:{reference}:{step.action}')")


def _open(page: Page, base_url: str, step: Step, day: list[dict], index: int) -> str:
    """Make a Booking of the step's kind in `day[index]` (Seat bookings: 2 Seats), open its Manage link for the grant,
    then the step itself; returns the reference."""
    page.set_viewport_size({"width": 1366, "height": 768})
    if step.whole:
        open_session(page, base_url)
        reference, _link = _open_whole_manage(
            page, base_url, _book_whole(page, day[index], _pair(base_url, day[index], "Kajo"))
        )
    else:
        reference, _link = _open_seat_manage(page, base_url, day[index], 2)
    page.goto(f"{base_url}/manage/{reference}{step.path}")
    page.get_by_role("heading", level=1, name=step.heading).wait_for()
    page.wait_for_function(f"() => !!sessionStorage.getItem('draft:change:{reference}:{step.action}')")
    return reference


def _ready(page: Page, base_url: str, step: Step, day: list[dict]):
    """Make the step's choices until "What will happen" shows; returns the confirm button."""
    if step is MOVE:
        page.locator(".cal-grid").wait_for()
        _choose_seats(page, day[2], 2)
        name = "Move 2 seats"
    elif step is VOUCHER:
        a11y.tab_to(page, page.locator("#seats-1"))
        a11y.press(page, "Space")
        name = "Give up 1 seat"
    elif step is MOVE_WHOLE:
        kajo = _pair(base_url, day[0], "Kajo")
        _choose_pair(page, day[0]["date"], kajo["id"], day[0]["id"])
        name = "Move booking"
    else:
        a11y.tab_to(page, page.locator("#remedy-refund"))
        a11y.press(page, "Space")
        name = "Cancel booking"
    page.get_by_role("heading", name="What will happen").wait_for()
    return page.get_by_role("button", name=name)


def _is_post(reference: str, step: Step):
    return lambda r: r.method == "POST" and urlsplit(r.url).path == f"/api/manage/{reference}{step.post}"


def _is_read(reference: str):
    return lambda r: r.method == "GET" and urlsplit(r.url).path == f"/api/manage/{reference}"


def _notice_has_focus(page: Page) -> None:
    page.wait_for_function("() => document.activeElement && document.activeElement.classList.contains('notice')")


# ------------------------------------------------------------------ Load fails


@pytest.mark.parametrize("step", STEPS, ids=IDS)
def test_a_failed_read_shows_the_heading_and_a_notice_not_not_available(page: Page, base_url, step):
    reference = "ZZZZZZZZ"  # the read is faked: no Booking is needed
    page.route(f"**/api/manage/{reference}", lambda route: route.fulfill(**_envelope(503, "try_again")))
    page.goto(f"{base_url}/manage/{reference}{step.path}")
    page.get_by_role("heading", level=1, name=step.heading).wait_for()
    notice = page.locator(".notice", has_text=LOAD_FAILED)
    notice.wait_for()
    assert _norm(notice.inner_text()) == LOAD_FAILED
    assert page.get_by_role("heading", name=NOT_AVAILABLE).count() == 0
    assert page.locator("section.confirming-step").count() == 0


# ------------------------------------------------------------------ 404 on submit


@pytest.mark.parametrize(("step", "index"), [(MOVE, 1), (VOUCHER, 1), (MOVE_WHOLE, 3), (CANCEL, 4)], ids=IDS)
def test_a_404_on_submit_is_not_available_and_drops_the_key(page: Page, base_url, day, step, index):
    reference = _open(page, base_url, step, day, index)
    button = _ready(page, base_url, step, day)
    page.route(f"**/api/manage/{reference}{step.post}", lambda route: route.fulfill(**_envelope(404, "not_found")))
    with page.expect_request(_is_post(reference, step)):
        button.click()
    page.get_by_role("heading", name=NOT_AVAILABLE).wait_for()
    assert page.get_by_role("heading", level=1, name=step.heading).count() == 0
    assert _slot(page, reference, step) is None


# ------------------------------------------------------------------ 503 on submit


@pytest.mark.parametrize(("step", "index"), [(MOVE, 1), (VOUCHER, 1), (MOVE_WHOLE, 5), (CANCEL, 6)], ids=IDS)
def test_a_503_on_submit_focuses_the_notice_and_keeps_the_key(page: Page, base_url, day, step, index):
    reference = _open(page, base_url, step, day, index)
    first_key = _slot(page, reference, step)
    button = _ready(page, base_url, step, day)
    page.route(f"**/api/manage/{reference}{step.post}", lambda route: route.fulfill(**_envelope(503, "try_again")))
    with page.expect_request(_is_post(reference, step)) as first:
        button.click()
    notice = page.locator(".notice", has_text=TRY_AGAIN)
    notice.wait_for()
    _notice_has_focus(page)
    assert first.value.headers["idempotency-key"] == first_key
    assert _slot(page, reference, step) == first_key  # no answer to rely on: the key stays
    # the choices stay, so the Guest can send again: with the same key
    with page.expect_request(_is_post(reference, step)) as second:
        button.click()
    _notice_has_focus(page)
    assert second.value.headers["idempotency-key"] == first_key
    assert _slot(page, reference, step) == first_key


def test_no_answer_on_submit_focuses_the_notice_and_keeps_the_key(page: Page, base_url, day):
    reference = _open(page, base_url, MOVE, day, 1)
    first_key = _slot(page, reference, MOVE)
    button = _ready(page, base_url, MOVE, day)
    page.route(f"**/api/manage/{reference}{MOVE.post}", lambda route: route.abort())
    with page.expect_request(_is_post(reference, MOVE)) as first:
        button.click()
    page.locator(".notice", has_text=TRY_AGAIN).wait_for()
    _notice_has_focus(page)
    assert first.value.headers["idempotency-key"] == first_key
    assert _slot(page, reference, MOVE) == first_key  # no answer at all: the key stays


# ------------------------------------------------------------------ Cutoff on submit


@pytest.mark.parametrize(("step", "index"), [(MOVE, 1), (VOUCHER, 1), (MOVE_WHOLE, 5), (CANCEL, 6)], ids=IDS)
def test_a_cutoff_on_submit_shows_the_cutoff_and_drops_the_key(page: Page, base_url, day2, step, index):
    reference = _open(page, base_url, step, day2, index)
    button = _ready(page, base_url, step, day2)
    cutoff_at = day2[index]["start"]  # any time: the Notice shows the Cutoff text
    page.route(
        f"**/api/manage/{reference}{step.post}",
        lambda route: route.fulfill(**_envelope(409, "cutoff_passed", cutoff_at=cutoff_at)),
    )
    with page.expect_request(_is_post(reference, step)):
        button.click()
    text = CUTOFF.format(72 if step.whole else 12)
    page.locator(".notice", has_text=text).wait_for()
    assert [_norm(t) for t in page.locator(".notice").all_inner_texts()] == [text]  # no refusal Notice
    assert page.locator("section.confirming-step").count() == 0
    assert _slot(page, reference, step) is None


# ------------------------------------------------------------------ booking_cancelled on submit


def test_booking_cancelled_on_move_seats_keeps_the_choices_and_reads_nothing_again(page: Page, base_url, day):
    reference = _open(page, base_url, MOVE, day, 1)
    button = _ready(page, base_url, MOVE, day)
    target = day[2]
    page.route(
        f"**/api/manage/{reference}{MOVE.post}", lambda route: route.fulfill(**_envelope(409, "booking_cancelled"))
    )
    reads = []
    page.on("request", lambda r: reads.append(r.url) if _is_read(reference)(r) else None)
    with page.expect_request(_is_post(reference, MOVE)):
        button.click()
    notice = page.locator(".notice", has_text=TRY_AGAIN)
    notice.wait_for()
    _notice_has_focus(page)
    page.wait_for_timeout(500)  # room for a late read
    assert reads == []  # the Booking is not read again
    assert page.locator("#seats-2").is_checked()  # the choices stay
    assert page.locator("#date").input_value() == _dotted(target["date"])
    assert page.locator(f"#session-{target['id']}").is_checked()
    assert page.locator("section.confirming-step").count() == 1


# the page's own choices: none is left after a reset
CHOSEN = {
    VOUCHER: "input[name=seats]:checked",
    MOVE_WHOLE: "input[name=pair]:checked",
    CANCEL: "input[name=remedy]:checked",
}


@pytest.mark.parametrize(
    ("step", "index"), [(VOUCHER, 1), (MOVE_WHOLE, 3), (CANCEL, 4)], ids=["voucher", "move-sauna", "cancel"]
)
def test_booking_cancelled_clears_the_choices_and_reads_the_booking_again(page: Page, base_url, day2, step, index):
    reference = _open(page, base_url, step, day2, index)
    first_key = _slot(page, reference, step)
    button = _ready(page, base_url, step, day2)
    page.route(
        f"**/api/manage/{reference}{step.post}",
        lambda route: route.fulfill(**_envelope(409, "booking_cancelled")),
    )
    with page.expect_request(_is_read(reference)):  # the Booking is read again after the refusal
        with page.expect_request(_is_post(reference, step)) as sent:
            button.click()
    assert sent.value.headers["idempotency-key"] == first_key
    notice = page.locator(".notice", has_text=TRY_AGAIN)
    notice.wait_for()
    _notice_has_focus(page)
    page.wait_for_function(
        f"(old) => {{ const k = sessionStorage.getItem('draft:change:{reference}:{step.action}'); "
        "return !!k && k !== old; }",
        arg=first_key,
    )  # a fresh step with a new key
    assert page.locator(CHOSEN[step]).count() == 0
    if step is MOVE_WHOLE:
        assert page.locator("#date").input_value() == ""
    assert page.locator("section.confirming-step").count() == 0


# ------------------------------------------------------------------ double click


def test_two_fast_clicks_on_confirm_send_one_post(page: Page, base_url, day):
    reference = _open(page, base_url, VOUCHER, day, 1)
    button = _ready(page, base_url, VOUCHER, day)
    posts = []
    page.on("request", lambda r: posts.append(r.url) if _is_post(reference, VOUCHER)(r) else None)
    button.evaluate("b => { b.click(); b.click(); }")  # both in one task: before React can disable the button
    page.get_by_role("heading", level=1, name="Seats given up").wait_for()
    page.wait_for_timeout(500)  # room for a late second POST
    assert len(posts) == 1
