"""The Administrator sign-in ends when it is idle or closed (AD-8, spec-admin-session-expiry), against the whole stack.

The server ends it 2 minutes after the last Administrator request, or about 30 seconds after the last Administrator
tab was closed or left. The page warns 1 minute before the idle limit and then leaves for Sign-in.

Time passes in both clocks at once (`skip`): Playwright's clock in the browser, and the sign-in's `expires_at` in the
store. Requests, and the answers to them, run in real time.
"""

from __future__ import annotations

import datetime as dt
import json
import time
from contextlib import contextmanager

import httpx
import psycopg
import pytest
from playwright.sync_api import Page, expect

from . import a11y, trust
from .admin import BOOKINGS, LOGIN, SIGN_IN, db_url, no_throttle, open_sign_in  # noqa: F401 (fixture)
from .guest import book_in_browser, free_windows, open_session

OUTBOX = "/admin/outbox"
LAST_DAY = "admin:last-day"
ME, LEFT = "**/api/admin/me", "**/api/admin/time-left"
SETTLE = 2.5  # a page repeats `/me` 2 s after it opened, and 2 s after another tab closed


def seconds_left(stack) -> float:
    """Of the one Administrator sign-in in the store, on the store's clock; negative once it has ended."""
    with psycopg.connect(db_url(stack)) as c:
        (row,) = c.execute(
            "SELECT extract(epoch FROM expires_at - app_now())::float FROM sessions WHERE role = 'admin'"
        ).fetchall()
    return row[0]


def skip(page: Page, stack, seconds: float) -> None:
    """`seconds` pass, for the store first and then for every tab of the browser."""
    with psycopg.connect(db_url(stack)) as c:
        c.execute(
            "UPDATE sessions SET expires_at = expires_at - make_interval(secs => %s) WHERE role = 'admin'", (seconds,)
        )
    page.clock.fast_forward(int(seconds * 1000))


def stop_clock(page: Page) -> None:
    """From here no timer of the page fires by itself: Playwright's clock otherwise runs on in real time."""
    page.clock.pause_at(page.evaluate("Date.now()") + 1000)
    page.wait_for_timeout(300)  # a question that was out has failed


def until(check, what: str, timeout: float = 5) -> None:
    deadline = time.monotonic() + timeout
    while not check():
        assert time.monotonic() < deadline, what
        time.sleep(0.05)


def settled(page: Page) -> None:
    page.wait_for_timeout(SETTLE * 1000)
    page.wait_for_load_state("networkidle")


def reported(page: Page, stack) -> None:
    """After input: its trailing report, due within 10 s, has been answered, so nothing more is on its way."""
    page.wait_for_timeout(500)
    skip(page, stack, 11)
    settled(page)


def sign_in(page: Page, base_url: str, stack) -> None:
    with psycopg.connect(db_url(stack)) as c:
        c.execute("DELETE FROM sessions WHERE role = 'admin'")
    page.clock.install()
    open_sign_in(page, base_url)
    page.fill("#email", LOGIN["email"])
    page.fill("#password", LOGIN["password"])
    page.get_by_role("button", name="Sign in").click()
    page.wait_for_url(base_url + BOOKINGS)
    page.locator("#date").wait_for()
    settled(page)


def open_tab(page: Page, base_url: str, path: str = OUTBOX) -> Page:
    tab = page.context.new_page()
    tab.goto(base_url + path)
    tab.get_by_role("heading", level=1).wait_for()
    settled(tab)
    return tab


def warning(page: Page):
    return page.get_by_role("dialog", name="You are about to be signed out")


def stay_button(page: Page):
    return warning(page).get_by_role("button", name="Stay signed in")


def signed_out(page: Page, base_url: str) -> None:
    page.wait_for_url(base_url + SIGN_IN)
    page.wait_for_selector("#password")
    assert page.evaluate(f"sessionStorage.getItem('{LAST_DAY}')") is None
    assert page.locator(".notice").count() == 0  # no extra copy


def api_refuses(base_url: str, token: str) -> None:
    r = httpx.get(base_url + "/api/admin/me", cookies={"bp_session": token}, verify=trust.context())
    assert r.status_code == 401 and r.json() == {"detail": {"error": "not_signed_in"}}


def token_of(page: Page) -> str:
    return next(c["value"] for c in page.context.cookies() if c["name"] == "bp_session")


@contextmanager
def held(page: Page, url: str):
    """Requests to `url` wait until the block ends, and then go through."""
    routes = []
    page.route(url, lambda route: routes.append(route))
    yield routes
    for route in routes:
        route.continue_()
    page.unroute(url)


def refuse_left(page: Page) -> list:
    """`time-left` gets no answer until `page.unroute(LEFT)`; the list grows by one for each question."""
    asked = []

    def refuse(route):
        asked.append(route.request.url)
        route.abort()

    page.route(LEFT, refuse)
    return asked


# ------------------------------------------------------------------ idle


def test_after_one_minute_the_warning_is_a_named_modal_dialog_that_passes_axe(page: Page, base_url, stack):
    sign_in(page, base_url, stack)
    page.keyboard.press("Shift")  # a keyboard user: the focus ring is drawn
    until(lambda: seconds_left(stack) > 119, "the key was not reported")
    page.wait_for_load_state("networkidle")
    skip(page, stack, 55)
    page.wait_for_timeout(500)
    assert warning(page).count() == 0
    skip(page, stack, 6)
    stay_button(page).wait_for()
    expect(stay_button(page)).to_be_focused()
    expect(warning(page)).to_have_accessible_description("You are signed out after 2 minutes without activity.")
    assert page.evaluate("document.querySelector('dialog').matches(':modal')")
    assert "session" not in warning(page).inner_text().lower()
    a11y.assert_focus_visible(page)
    a11y.check_axe(page)
    a11y.check_axe_at_320(page)
    a11y.no_horizontal_scroll(page)
    assert 0 < seconds_left(stack) < 60  # neither the question nor the warning extended anything


@pytest.mark.parametrize("how", ["button", "Escape"])
def test_stay_signed_in_gives_two_full_minutes_and_focus_back(page: Page, base_url, stack, how):
    sign_in(page, base_url, stack)
    outbox = page.get_by_role("link", name="Outbox")
    outbox.focus()
    skip(page, stack, 61)
    stay_button(page).wait_for()
    page.mouse.move(40, 40)  # under the warning, only its button or Escape counts
    page.keyboard.press("Tab")
    page.wait_for_timeout(500)
    assert seconds_left(stack) < 60 and warning(page).is_visible()
    if how == "button":
        stay_button(page).click()
    else:
        page.keyboard.press("Escape")
    expect(warning(page)).to_have_count(0)
    expect(outbox).to_be_focused()
    assert seconds_left(stack) > 110
    skip(page, stack, 50)
    page.wait_for_timeout(500)
    assert warning(page).count() == 0
    skip(page, stack, 11)
    stay_button(page).wait_for()  # and it warns again


def test_the_warning_leaves_the_page_under_it_alone(page: Page, base_url, stack):
    """An open calendar stays open through the warning and Escape, and a date half typed is neither committed nor
    called wrong when the warning takes focus."""
    sign_in(page, base_url, stack)
    page.get_by_role("button", name="Choose from calendar").click()
    page.locator(".date-pop [aria-current=date]").wait_for()
    reported(page, stack)
    skip(page, stack, 65)
    stay_button(page).wait_for()
    page.keyboard.press("Escape")
    expect(warning(page)).to_have_count(0)
    expect(page.locator(".date-pop [aria-current=date]")).to_be_focused()

    page.keyboard.press("Escape")
    page.locator("#date").fill("")
    page.keyboard.type("12.")
    reported(page, stack)
    skip(page, stack, 65)
    stay_button(page).wait_for()
    assert page.locator(".field-error").count() == 0
    page.keyboard.press("Escape")
    expect(page.locator("#date")).to_be_focused()
    assert page.locator("#date").input_value() == "12."


def test_stay_after_the_sign_in_ended_goes_to_sign_in(page: Page, base_url, stack):
    sign_in(page, base_url, stack)
    skip(page, stack, 61)
    stay_button(page).wait_for()
    with psycopg.connect(db_url(stack)) as c:
        c.execute("DELETE FROM sessions")
    stay_button(page).click()
    signed_out(page, base_url)


def test_stay_without_an_answer_shows_the_notice(page: Page, base_url, stack):
    sign_in(page, base_url, stack)
    skip(page, stack, 61)
    stay_button(page).wait_for()
    page.route(ME, lambda route: route.abort())
    stay_button(page).click()
    expect(page.locator(".notice")).to_be_focused()
    assert page.locator(".notice").inner_text() == "The page could not be shown, please try again."
    assert page.locator("#date").count() == 0 and page.locator("dialog").count() == 0


def test_after_two_minutes_the_page_goes_to_sign_in(page: Page, base_url, stack):
    sign_in(page, base_url, stack)
    token = token_of(page)
    skip(page, stack, 61)
    stay_button(page).wait_for()
    page.wait_for_load_state("networkidle")
    skip(page, stack, 60)
    signed_out(page, base_url)
    api_refuses(base_url, token)


def test_at_the_limit_without_an_answer_guest_data_is_gone(page: Page, base_url, stack):
    sign_in(page, base_url, stack)
    page.route(LEFT, lambda route: route.abort())
    skip(page, stack, 61)
    stay_button(page).wait_for()  # the warning comes without an answer, too
    skip(page, stack, 60)
    page.locator(".notice").wait_for()
    assert page.locator("#date").count() == 0 and page.locator("dialog").count() == 0
    assert page.url == base_url + BOOKINGS


def test_a_device_that_wakes_without_a_network_goes_to_sign_in_once_it_is_back(page: Page, base_url, stack):
    sign_in(page, base_url, stack)
    page.context.set_offline(True)
    skip(page, stack, 3600)
    page.locator(".notice").wait_for()
    assert page.locator("#date").count() == 0 and page.locator("dialog").count() == 0
    stop_clock(page)  # so only the browser's own `online` event can ask, not the 3 s interval
    page.context.set_offline(False)
    page.wait_for_url(base_url + SIGN_IN)
    page.clock.resume()
    signed_out(page, base_url)


def test_the_notice_asks_again_by_itself_when_the_browser_reports_no_change(page: Page, base_url, stack):
    """The network can be up before the server is reachable, so `online` alone is not enough, and nor is one retry."""
    sign_in(page, base_url, stack)
    asked = refuse_left(page)
    skip(page, stack, 3600)
    page.locator(".notice").wait_for()
    for _ in range(2):
        before = len(asked)
        page.clock.fast_forward(3_500)
        until(lambda: page.evaluate("1") and len(asked) > before, "the page stopped asking")
        page.wait_for_timeout(300)
        assert page.locator(".notice").is_visible() and page.url == base_url + BOOKINGS
    page.unroute(LEFT)
    page.clock.fast_forward(3_500)
    signed_out(page, base_url)


def test_the_notice_does_not_ask_while_hidden_and_asks_at_once_when_shown_again(page: Page, base_url, stack):
    sign_in(page, base_url, stack)
    asked = refuse_left(page)
    skip(page, stack, 3600)
    page.locator(".notice").wait_for()
    page.evaluate("Object.defineProperty(document, 'hidden', { configurable: true, get: () => true })")
    page.wait_for_timeout(300)
    before = len(asked)
    page.clock.fast_forward(7_000)
    page.wait_for_timeout(300)
    assert len(asked) == before
    stop_clock(page)  # so only being shown again can ask, not the 3 s interval
    page.unroute(LEFT)
    page.evaluate("delete document.hidden; document.dispatchEvent(new Event('visibilitychange'))")
    page.wait_for_url(base_url + SIGN_IN)
    page.clock.resume()
    signed_out(page, base_url)


def test_the_notice_neither_extends_a_sign_in_nor_leaves_while_it_lasts(page: Page, base_url, stack):
    sign_in(page, base_url, stack)
    with held(page, LEFT) as asked:
        page.clock.fast_forward(125_000)  # only the browser's time passes: the server has time left
        until(lambda: page.evaluate("1") and asked, "the server was not asked")
        asked.pop().abort()
        page.locator(".notice").wait_for()
    before = seconds_left(stack)
    with page.expect_response(LEFT) as answer:
        page.clock.fast_forward(3_500)
    assert answer.value.status == 200
    page.wait_for_timeout(300)
    assert page.locator(".notice").is_visible() and page.url == base_url + BOOKINGS
    assert seconds_left(stack) < before
    skip(page, stack, 125)  # an answer with time left does not end the questions
    signed_out(page, base_url)


def test_a_device_that_wakes_past_the_limit_hides_guest_data_before_the_check(page: Page, base_url, stack):
    window = free_windows(base_url)[2]
    guest = page.context.browser.new_context(base_url=base_url, ignore_https_errors=True).new_page()
    try:
        open_session(guest, base_url)
        book_in_browser(guest, window, 1, "Solveig Haugland")
    finally:
        guest.context.close()
    sign_in(page, base_url, stack)
    page.goto(f"{base_url}{BOOKINGS}?date={window['date']}")
    name = page.get_by_text("Solveig Haugland", exact=True)
    name.wait_for()
    settled(page)
    with held(page, LEFT) as asked:
        skip(page, stack, 3600)
        until(lambda: page.evaluate("1") and asked, "the server was not asked")
        assert not name.is_visible() and not page.locator("header.admin-bar").is_visible()
        page.mouse.move(60, 60)  # waking the device by hand is not activity
        page.wait_for_timeout(300)
    signed_out(page, base_url)
    assert page.get_by_text("Solveig Haugland").count() == 0


@pytest.mark.parametrize("warned", [False, True], ids=["plenty-left", "under-a-minute-left"])
def test_a_page_hidden_at_its_own_limit_comes_back_when_the_server_has_time_left(page: Page, base_url, stack, warned):
    """Only the browser's time passes. Hiding the page commits no typed date, and focus returns; with under 60 s left
    the page and the warning come together, and focus returns when the warning closes."""
    sign_in(page, base_url, stack)
    date = page.locator("#date")
    other_day = dt.datetime.strptime(date.input_value(), "%d.%m.%Y") + dt.timedelta(days=3)
    date.fill("")
    page.keyboard.type(other_day.strftime("%d.%m.%Y"))
    reported(page, stack)
    expect(date).to_be_focused()
    if warned:
        with psycopg.connect(db_url(stack)) as c:
            c.execute("UPDATE sessions SET expires_at = app_now() + interval '45 seconds' WHERE role = 'admin'")
    url, reads = page.url, []
    page.on("request", lambda r: reads.append(r.url) if "/api/admin/bookings" in r.url else None)
    with held(page, LEFT) as asked:
        page.clock.fast_forward(125_000)
        until(lambda: page.evaluate("1") and asked, "the server was not asked")
        page.wait_for_timeout(500)
        assert not date.is_visible() and not page.locator("header.admin-bar").is_visible()
    date.wait_for()
    if warned:
        expect(stay_button(page)).to_be_focused()
        page.keyboard.press("Escape")
        expect(warning(page)).to_have_count(0)
    expect(date).to_be_focused()
    assert warning(page).count() == 0
    assert date.input_value() == other_day.strftime("%d.%m.%Y")
    assert page.url == url and reads == []


# ------------------------------------------------------------------ activity


@pytest.mark.parametrize("report", ["answered", "under way", "failed"])
def test_an_old_time_left_answer_never_warns_an_active_user(page: Page, base_url, stack, report):
    """The question is asked, then comes input, and then the answer from before it: 2 seconds left."""
    sign_in(page, base_url, stack)
    questions, reports = [], []
    page.route(LEFT, lambda route: questions.append(route))
    skip(page, stack, 61)
    until(lambda: page.evaluate("1") and questions, "the server was not asked")
    if report == "under way":
        page.route(ME, lambda route: reports.append(route))
    elif report == "failed":
        page.route(ME, lambda route: route.abort())
    page.mouse.move(100, 200)
    page.wait_for_timeout(500)
    questions[0].fulfill(status=200, content_type="application/json", body=json.dumps({"seconds_left": 2}))
    page.wait_for_timeout(3000)  # past those 2 seconds
    assert warning(page).count() == 0 and page.locator("#date").is_visible()
    if report == "under way":
        assert reports
        reports[0].continue_()
    if report != "failed":
        until(lambda: page.evaluate("1") and seconds_left(stack) > 100, "the input was not reported")
        assert warning(page).count() == 0


def test_input_without_any_other_request_keeps_the_sign_in(page: Page, base_url, stack):
    sign_in(page, base_url, stack)
    acts = [
        lambda: page.mouse.move(100, 200),
        lambda: page.keyboard.press("Shift"),
        lambda: page.mouse.wheel(0, 40),
        lambda: page.mouse.move(120, 220),
    ]
    for act in acts:
        skip(page, stack, 50)
        act()
        until(lambda: seconds_left(stack) > 110, "the input was not reported")
        page.wait_for_load_state("networkidle")
        assert warning(page).count() == 0


def test_activity_is_reported_at_once_then_once_per_ten_seconds(page: Page, base_url, stack):
    sign_in(page, base_url, stack)
    reports = []
    page.on("request", lambda r: reports.append(r.url) if r.url.endswith("/api/admin/me") else None)
    skip(page, stack, 20)
    page.mouse.move(100, 200)
    page.wait_for_timeout(500)
    assert len(reports) == 1
    for x in range(5):
        page.mouse.move(110 + x, 200)
    page.wait_for_timeout(500)
    assert len(reports) == 1
    skip(page, stack, 10)  # the trailing one
    until(lambda: page.evaluate("1") and len(reports) == 2, "no trailing report")
    page.wait_for_timeout(500)
    skip(page, stack, 20)
    page.wait_for_timeout(500)
    assert len(reports) == 2  # nothing more without input


def test_a_failed_report_is_repeated_at_the_next_input(page: Page, base_url, stack):
    sign_in(page, base_url, stack)
    skip(page, stack, 40)
    page.route(ME, lambda route: route.abort())
    page.mouse.move(100, 200)
    page.wait_for_timeout(500)
    assert seconds_left(stack) < 85
    assert page.locator("#date").is_visible() and page.locator(".notice").count() == 0
    page.unroute(ME)
    skip(page, stack, 11)
    page.wait_for_timeout(300)
    page.mouse.move(120, 220)
    until(lambda: seconds_left(stack) > 110, "the failed report was not repeated")


# ------------------------------------------------------------------ several tabs


def test_activity_in_one_tab_keeps_the_other_without_a_warning(page: Page, base_url, stack):
    sign_in(page, base_url, stack)
    other = open_tab(page, base_url)
    settled(page)
    skip(page, stack, 50)
    other.mouse.move(100, 200)
    until(lambda: seconds_left(stack) > 110, "the input was not reported")
    skip(page, stack, 20)
    page.wait_for_timeout(500)
    assert warning(page).count() == 0 and warning(other).count() == 0


def test_activity_in_one_tab_closes_the_warning_in_the_other(page: Page, base_url, stack):
    sign_in(page, base_url, stack)
    other = open_tab(page, base_url)
    skip(page, stack, 65)
    stay_button(page).wait_for()
    stay_button(other).wait_for()
    stay_button(other).click()
    expect(warning(other)).to_have_count(0)
    page.wait_for_load_state("networkidle")
    skip(page, stack, 10)
    expect(warning(page)).to_have_count(0)
    assert page.locator("#date").is_visible()


# ------------------------------------------------------------------ closing


@pytest.mark.parametrize("how", ["closed", "left"])
def test_the_last_tab_closed_ends_the_sign_in_after_30_seconds(page: Page, base_url, stack, how):
    sign_in(page, base_url, stack)
    context, token = page.context, token_of(page)
    keep = context.new_page()  # a Guest page: it neither ends nor extends the sign-in
    keep.goto(base_url + "/")
    if how == "closed":
        page.close()
    else:
        page.goto(base_url + "/")
    until(lambda: seconds_left(stack) <= 30, "the close was not reported")
    keep.goto(base_url + "/book-seats")
    keep.wait_for_load_state("networkidle")
    time.sleep(SETTLE)
    assert 0 < seconds_left(stack) < 30
    skip(keep, stack, 31)
    api_refuses(base_url, token)
    keep.goto(base_url + BOOKINGS)
    keep.wait_for_url(base_url + SIGN_IN)


def test_a_tab_reopened_within_30_seconds_is_still_signed_in(page: Page, base_url, stack):
    sign_in(page, base_url, stack)
    context = page.context
    page.close()
    until(lambda: seconds_left(stack) <= 30, "the close was not reported")
    again = context.new_page()
    again.goto(base_url + BOOKINGS)
    again.locator("#date").wait_for()
    assert seconds_left(stack) > 100


def test_closing_one_of_two_tabs_keeps_the_other_signed_in(page: Page, base_url, stack):
    sign_in(page, base_url, stack)
    other = open_tab(page, base_url)
    with page.expect_response(ME):  # it answers for itself at once
        other.close()
    settled(page)
    assert seconds_left(stack) > 100
    page.reload()
    page.locator("#date").wait_for()


def test_a_leave_that_arrives_late_does_not_sign_out_the_other_tab(page: Page, base_url, stack):
    sign_in(page, base_url, stack)
    other = open_tab(page, base_url)
    with page.expect_response(ME):
        other.close()
    page.evaluate("fetch('/api/admin/leave', {method: 'POST'}).then((r) => r.json())")  # after the first answer
    assert seconds_left(stack) <= 30
    until(lambda: page.evaluate("1") and seconds_left(stack) > 100, "no second answer")


def test_a_leave_that_arrives_after_the_reloaded_page_does_not_sign_it_out(page: Page, base_url, stack):
    sign_in(page, base_url, stack)
    with page.expect_response(ME):  # the new page's first
        page.reload(wait_until="commit")
    page.evaluate("fetch('/api/admin/leave', {method: 'POST'}).then((r) => r.json())")
    assert seconds_left(stack) <= 30
    until(lambda: page.evaluate("1") and seconds_left(stack) > 100, "the new page did not repeat its check")


def test_a_lost_close_report_leaves_the_idle_limit(page: Page, base_url, stack):
    sign_in(page, base_url, stack)
    page.evaluate(  # a route does not see the requests of a page that is going away
        "(() => { const send = window.fetch; window.fetch = (url, o) => "
        "url === '/api/admin/leave' ? Promise.reject(new TypeError()) : send(url, o); })()"
    )
    page.goto(base_url + "/")
    page.wait_for_load_state("networkidle")
    assert 30 < seconds_left(stack) <= 120


def test_reload_day_changes_and_outbox_never_sign_out(page: Page, base_url, stack):
    sign_in(page, base_url, stack)
    left = []
    page.on("request", lambda r: left.append(r.url) if r.url.endswith("/api/admin/leave") else None)
    page.get_by_role("link", name="Next day").click()
    page.wait_for_url("**/admin/bookings?date=*")
    page.get_by_role("link", name="Outbox").click()
    page.get_by_role("heading", level=1, name="Outbox").wait_for()
    page.get_by_role("link", name="Booking list").click()
    page.locator("#date").wait_for()
    settled(page)
    assert left == [] and seconds_left(stack) > 100  # these leave no page
    for _ in range(2):
        page.reload()
        page.locator("#date").wait_for()
    settled(page)
    assert seconds_left(stack) > 100
    assert page.url.startswith(base_url + BOOKINGS)


def test_a_guest_booking_in_the_same_browser_survives_the_end_of_the_sign_in(page: Page, base_url, stack):
    """The Guest's requests do not extend the sign-in. When it ends, Pay is answered `401 no_session`, Review opens a
    new session, and the next Pay books with the same draft."""
    window = free_windows(base_url)[3]
    sign_in(page, base_url, stack)
    page.goto(base_url + "/book-seats")
    page.wait_for_selector(".cal-grid")
    page.evaluate(
        "d => sessionStorage.setItem('draft:seats', JSON.stringify(d))",
        {
            "date": window["date"],
            "seats": 2,
            "window_id": window["id"],
            "name": "Ingrid Hansen",
            "email": "ingrid@example.com",
        },
    )
    page.goto(base_url + "/book-seats/review")
    pay = page.get_by_role("button", name="Pay NOK 500")
    pay.wait_for()
    page.wait_for_load_state("networkidle")
    assert seconds_left(stack) <= 30
    skip(page, stack, 31)
    page.get_by_role("checkbox").check()
    pay.click()
    page.locator(".notice", has_text="please try again").wait_for()
    pay.click()
    page.wait_for_url("**/confirmation/*")
    page.get_by_role("heading", level=1, name="Booking confirmed").wait_for()
