"""Sign-in and sign-out in the browser (FR-15, FR-21, FR-22, FR-23, UX-DR3, UX-DR30, UX-DR33), against the whole stack.

- The Administrator signs in and out with the keyboard alone (every key through `a11y.press` / `a11y.tab_to`): Sign-in
  shows the bar with the name only, then the heading, Email, Password and "Sign in"; the Booking list shows the bar
  with Booking list, Outbox and Sign out and has focus on its heading; Sign out leads back to Sign-in, and the
  browser's Back then leaves for the page before Sign-in.
- The Administrator session keeps one history entry (AD-27): signing in, every day change (typed, picked from the
  calendar, Previous day, Next day, Today) and Booking list <-> Outbox replace it, so `history.length` never grows,
  and the bar's Booking list link returns to the last day shown (forgotten at Sign out and Sign-in, so a new sign-in
  opens today); after Sign out, Back once lands on Landing and no guest name or Reference from the Booking list is
  ever in the DOM. Guest pages still add an entry.
- Sign out, and a 401 on the Booking list or the Outbox, load Sign-in as a new document.
- A wrong password shows the Error summary "Wrong email or password" with no Field error, and the title starts with
  "Error: ".
- An anonymous visit to `/admin/bookings` (or `/admin`) renders nothing of the page and lands on Sign-in.
- axe reports no A or AA failure on Sign-in (also with the Error summary) and the Booking list, and neither scrolls
  sideways at 1024, 1366 or 1920 px.
- Neither the test password nor the session token appears in `docker compose -p booking_e2e logs`.
"""

from __future__ import annotations

import datetime as dt

import httpx
import psycopg
import pytest
from playwright.sync_api import Page

from . import a11y, trust
from .admin import BOOKINGS, LOGIN, SIGN_IN, db_url, no_throttle, open_sign_in, type_login  # noqa: F401 (fixture)
from .guest import book_in_browser, free_windows, open_session

OUTBOX = "/admin/outbox"
LANDING = "/"
LENGTH = "history.length"
LAST_DAY = "admin:last-day"  # `lib/admin-view`'s key for the last day the Booking list showed

# Set in the signed-in document; a page that still has it after Sign-in shows was never left (router.replace).
MARK = "window.__signedInDocument = true"
UNMARKED = "window.__signedInDocument === undefined"

# Runs in every document of the tab: once `e2e-watch` lists texts, any of them in the DOM, even for a moment, is kept
# in `e2e-leak`. sessionStorage outlives the documents of the tab, so it covers Back, too.
WATCH = """(() => {
  const look = () => {
    const watch = sessionStorage.getItem('e2e-watch');
    if (!watch || !document.documentElement) return;
    const text = document.documentElement.textContent;
    for (const s of JSON.parse(watch)) if (text.includes(s)) sessionStorage.setItem('e2e-leak', s);
  };
  new MutationObserver(look).observe(document, {childList: true, subtree: true, characterData: true});
  // a page restored whole from the back/forward cache runs no init script and may mutate nothing: scan it on show
  window.addEventListener('pageshow', look);
  look();
})()"""


def test_sign_in_and_out_with_the_keyboard_alone(page: Page, base_url):
    page.goto(base_url + LANDING)
    open_sign_in(page, base_url)
    assert page.title() == "Sign in – Saunalöyly"
    bar = page.locator("header.admin-bar")
    assert bar.inner_text().strip() == "Saunalöyly"  # the name only
    order = page.evaluate("""() => Array.from(document.querySelectorAll(
        'header.admin-bar, h1, label[for=email], label[for=password], button[type=submit]'))
        .map(e => e.tagName.toLowerCase() + ':' + e.textContent.trim())""")
    assert order == ["header:Saunalöyly", "h1:Sign in", "label:Email", "label:Password", "button:Sign in"]
    assert [c["name"] for c in page.context.cookies()] == ["bp_session"]
    guest_token = page.context.cookies()[0]["value"]

    type_login(page, LOGIN["password"])
    page.wait_for_url(base_url + BOOKINGS)
    heading = page.get_by_role("heading", level=1, name="Booking list")
    heading.wait_for()
    page.wait_for_function("document.activeElement && document.activeElement.tagName === 'H1'")
    assert page.title() == "Booking list – Saunalöyly"
    nav = page.get_by_role("navigation", name="Administrator")
    assert [x.strip() for x in nav.locator("a, button").all_inner_texts()] == ["Booking list", "Outbox", "Sign out"]
    assert nav.get_by_role("link", name="Booking list").get_attribute("aria-current") == "page"
    admin_token = page.context.cookies()[0]["value"]
    assert admin_token != guest_token  # rotated at sign-in

    # focus is on the heading, the last stop of the page for now; Sign out is the stop before it
    a11y.press(page, "Shift+Tab")
    assert nav.get_by_role("button", name="Sign out").evaluate("el => el === document.activeElement")
    a11y.press_to_leave(page, "Enter", base_url + SIGN_IN)  # Sign out loads Sign-in as a new document
    page.wait_for_selector("#password")
    assert page.context.cookies() == [] or page.context.cookies()[0]["value"] != admin_token

    # the old token grants nothing
    r = httpx.get(base_url + "/api/admin/me", cookies={"bp_session": admin_token}, verify=trust.context())
    assert r.status_code == 401 and r.json() == {"detail": {"error": "not_signed_in"}}

    # Back leaves for the page before Sign-in: the session kept one history entry, and Sign out replaced it
    page.go_back()
    page.wait_for_url(base_url + LANDING)
    page.goto(base_url + BOOKINGS)
    page.wait_for_url(base_url + SIGN_IN)


def _wait_for_sign_in(page: Page, base_url: str) -> None:
    page.wait_for_url(base_url + SIGN_IN)
    page.wait_for_selector("#password")
    assert page.get_by_role("heading", level=1).inner_text() == "Sign in"


def _dotted(d: dt.date) -> str:
    return d.strftime("%d.%m.%Y")


def _wait_for_day(page: Page, base_url: str, d: dt.date) -> None:
    page.wait_for_url(f"{base_url}{BOOKINGS}?date={d.isoformat()}")
    page.wait_for_function(
        "d => document.querySelector('#date') && document.querySelector('#date').value === d", arg=_dotted(d)
    )
    page.wait_for_load_state("networkidle")


def test_back_after_sign_out_never_shows_guest_data(page: Page, base_url, browser):
    """Matrix rows Sign in, Day changes, Admin bar, and Sign out then Back: never `page.goto` inside the session, which
    would add an entry of its own."""
    window = free_windows(base_url)[2]
    guest = browser.new_context(base_url=base_url, ignore_https_errors=True).new_page()
    try:
        open_session(guest, base_url)
        reference = book_in_browser(guest, window, 1, "Solveig Haugland")["booking"]["reference"]
    finally:
        guest.context.close()
    guest_data = ["Solveig Haugland", reference]
    day = dt.date.fromisoformat(window["date"])

    page.add_init_script(WATCH)
    page.goto(base_url + LANDING)
    open_sign_in(page, base_url)
    entries = page.evaluate(LENGTH)
    type_login(page, LOGIN["password"])
    page.wait_for_url(base_url + BOOKINGS)
    page.locator("#date").wait_for()
    assert page.evaluate(LENGTH) == entries  # Sign-in's entry was replaced

    # a typed date
    typed = day + dt.timedelta(days=2)
    field = page.locator("#date")
    field.fill(_dotted(typed))
    field.press("Enter")
    _wait_for_day(page, base_url, typed)
    assert page.evaluate(LENGTH) == entries

    # a calendar pick, in the month the calendar opens on
    picked = (
        typed - dt.timedelta(days=1)
        if (typed - dt.timedelta(days=1)).month == typed.month
        else typed + dt.timedelta(days=1)
    )
    page.get_by_role("button", name="Choose from calendar").click()
    page.locator(".date-pop").get_by_role(
        "button", name=f"{picked.day} {picked.strftime('%B')} {picked.year}", exact=True
    ).click()
    _wait_for_day(page, base_url, picked)
    assert page.evaluate(LENGTH) == entries

    # Previous day down to the day before the Booking's, then Next day onto it
    shown = picked
    while shown > day - dt.timedelta(days=1):
        page.get_by_role("link", name="Previous day").click()
        shown -= dt.timedelta(days=1)
        _wait_for_day(page, base_url, shown)
        assert page.evaluate(LENGTH) == entries
    page.get_by_role("link", name="Next day").click()
    _wait_for_day(page, base_url, day)
    assert page.evaluate(LENGTH) == entries
    page.get_by_text("Solveig Haugland", exact=True).wait_for()
    assert page.get_by_text(reference, exact=True).count() == 1

    # Next day, then Today (spec-booking-list-today-link), then the Booking's day typed again
    page.get_by_role("link", name="Next day").click()
    _wait_for_day(page, base_url, day + dt.timedelta(days=1))
    assert page.evaluate(LENGTH) == entries
    link = page.get_by_role("link", name="Today", exact=True)
    now = dt.date.fromisoformat(link.get_attribute("href").split("?date=")[1])  # the admin answer's today
    link.click()
    _wait_for_day(page, base_url, now)
    assert page.evaluate(LENGTH) == entries
    field.fill(_dotted(day))
    field.press("Enter")
    _wait_for_day(page, base_url, day)
    assert page.evaluate(LENGTH) == entries
    page.get_by_text("Solveig Haugland", exact=True).wait_for()

    nav = page.get_by_role("navigation", name="Administrator")
    nav.get_by_role("link", name="Outbox").click()
    page.wait_for_url(base_url + OUTBOX)
    page.get_by_role("heading", level=1, name="Outbox").wait_for()
    page.wait_for_load_state("networkidle")
    assert page.evaluate(LENGTH) == entries
    # Outbox, then Booking list returns to the last day (spec-b2-booking-list-remembers-day), still in the one entry
    nav.get_by_role("link", name="Booking list").click()
    _wait_for_day(page, base_url, day)
    assert page.evaluate(LENGTH) == entries
    page.get_by_text("Solveig Haugland", exact=True).wait_for()

    page.evaluate(MARK)
    nav.get_by_role("button", name="Sign out").click()
    _wait_for_sign_in(page, base_url)
    assert page.evaluate(UNMARKED)  # Sign-in is a new document, not the signed-in one
    assert page.evaluate(LENGTH) == entries
    page.evaluate("s => sessionStorage.setItem('e2e-watch', JSON.stringify(s))", guest_data)

    page.go_back()
    page.wait_for_url(base_url + LANDING)
    page.wait_for_load_state("networkidle")
    html = page.content()
    assert not any(s in html for s in guest_data)
    assert page.evaluate("sessionStorage.getItem('e2e-leak')") is None


def test_the_booking_list_link_starts_on_today_after_a_new_sign_in(page: Page, base_url):
    """spec-b2-booking-list-remembers-day: Sign out forgets the last day, and so does a new Sign-in (a day left in the
    tab before it), so the Booking list link then opens today, not the day shown before Sign out."""
    page.goto(base_url + LANDING)
    open_sign_in(page, base_url)
    type_login(page, LOGIN["password"])
    page.wait_for_url(base_url + BOOKINGS)
    page.wait_for_function(f"sessionStorage.getItem('{LAST_DAY}')")  # the API's today, once it has answered
    today = dt.date.fromisoformat(page.evaluate(f"sessionStorage.getItem('{LAST_DAY}')"))
    page.wait_for_function("d => document.querySelector('#date').value === d", arg=_dotted(today))

    page.get_by_role("link", name="Next day").click()
    _wait_for_day(page, base_url, today + dt.timedelta(days=1))
    assert page.evaluate(f"sessionStorage.getItem('{LAST_DAY}')") == (today + dt.timedelta(days=1)).isoformat()

    page.get_by_role("navigation", name="Administrator").get_by_role("button", name="Sign out").click()
    _wait_for_sign_in(page, base_url)
    assert page.evaluate(f"sessionStorage.getItem('{LAST_DAY}')") is None
    page.wait_for_load_state("networkidle")
    page.evaluate(f"sessionStorage.setItem('{LAST_DAY}', '{(today + dt.timedelta(days=1)).isoformat()}')")

    type_login(page, LOGIN["password"])
    page.wait_for_url(base_url + BOOKINGS)
    page.locator("#date").wait_for()
    page.get_by_role("navigation", name="Administrator").get_by_role("link", name="Booking list").click()
    _wait_for_day(page, base_url, today)


def test_guest_pages_still_add_a_history_entry(page: Page, base_url):
    page.goto(base_url + LANDING)
    page.wait_for_load_state("networkidle")
    entries = page.evaluate(LENGTH)
    page.get_by_role("link", name="Book seats", exact=True).first.click()
    page.wait_for_url(base_url + "/book-seats")
    assert page.evaluate(LENGTH) == entries + 1


def _sign_in_and_mark(page: Page, base_url: str) -> None:
    open_sign_in(page, base_url)
    type_login(page, LOGIN["password"])
    page.wait_for_url(base_url + BOOKINGS)
    page.locator("#date").wait_for()
    page.wait_for_load_state("networkidle")
    page.evaluate(MARK)


def _expire_sign_in(stack) -> None:
    with psycopg.connect(db_url(stack)) as c:
        c.execute("DELETE FROM sessions")


def test_a_401_on_the_booking_list_loads_sign_in_as_a_new_document(page: Page, base_url, stack):
    _sign_in_and_mark(page, base_url)
    page.wait_for_function(f"sessionStorage.getItem('{LAST_DAY}')")
    _expire_sign_in(stack)
    # the page's reports of activity (AdminIdle) get through, so the 401 is the Booking list's own read
    page.route("**/api/admin/me", lambda route: route.fulfill(status=200, content_type="application/json", body="{}"))
    page.get_by_role("link", name="Next day").click()
    _wait_for_sign_in(page, base_url)
    assert page.evaluate(UNMARKED)
    assert page.evaluate(f"sessionStorage.getItem('{LAST_DAY}')") is None  # the view choices are forgotten


def test_a_401_on_the_outbox_loads_sign_in_as_a_new_document(page: Page, base_url, stack):
    _sign_in_and_mark(page, base_url)
    page.wait_for_function(f"sessionStorage.getItem('{LAST_DAY}')")
    _expire_sign_in(stack)
    # the guard lets the Outbox through, so the 401 is the Outbox's own read
    page.route("**/api/admin/me", lambda route: route.fulfill(status=200, content_type="application/json", body="{}"))
    page.get_by_role("navigation", name="Administrator").get_by_role("link", name="Outbox").click()
    _wait_for_sign_in(page, base_url)
    assert page.evaluate(UNMARKED)
    assert page.evaluate(f"sessionStorage.getItem('{LAST_DAY}')") is None  # the view choices are forgotten


def test_a_401_on_the_guard_loads_sign_in_as_a_new_document(page: Page, base_url, stack):
    _sign_in_and_mark(page, base_url)
    _expire_sign_in(stack)
    # the Outbox page mounts its own guard, whose `GET /api/admin/me` is the first read to answer 401
    page.get_by_role("navigation", name="Administrator").get_by_role("link", name="Outbox").click()
    _wait_for_sign_in(page, base_url)
    assert page.evaluate(UNMARKED)


def test_sign_out_after_the_sign_in_expired_loads_sign_in_as_a_new_document(page: Page, base_url, stack):
    _sign_in_and_mark(page, base_url)
    _expire_sign_in(stack)
    page.get_by_role("navigation", name="Administrator").get_by_role("button", name="Sign out").click()
    _wait_for_sign_in(page, base_url)
    assert page.evaluate(UNMARKED)


def test_a_wrong_password_shows_the_error_summary_and_the_error_title(page: Page, base_url):
    open_sign_in(page, base_url)
    type_login(page, "not the right password")
    summary = page.locator("[data-error-summary]")
    summary.wait_for()
    assert summary.inner_text().strip() == "Wrong email or password"
    page.wait_for_function("document.title === 'Error: Sign in – Saunalöyly'")
    assert page.locator(".field-error").count() == 0
    assert page.locator("[aria-invalid]").count() == 0
    assert page.evaluate("document.activeElement.hasAttribute('data-error-summary')")
    a11y.check_axe(page)
    assert page.url == base_url + SIGN_IN


def test_a_lost_session_is_reopened_and_the_sign_in_retried_once(page: Page, base_url, stack):
    """Matrix row "No session": the page's session is gone when Sign in is pressed, so the first attempt answers
    `401 no_session`; the page opens a new session, tries once more and lands on the Booking list."""
    open_sign_in(page, base_url)
    with psycopg.connect(f"postgresql://postgres:booking@127.0.0.1:{stack.db_port}/booking") as c:
        c.execute("DELETE FROM sessions")
    calls = []
    page.on(
        "request",
        lambda req: (
            calls.append(req.url.removeprefix(base_url)) if req.method == "POST" and "/api/" in req.url else None
        ),
    )
    type_login(page, LOGIN["password"])
    page.wait_for_url(base_url + BOOKINGS)
    page.get_by_role("heading", level=1, name="Booking list").wait_for()
    assert calls == ["/api/admin/sign-in", "/api/session", "/api/admin/sign-in"]


@pytest.mark.parametrize("path", [BOOKINGS, "/admin"])
def test_an_anonymous_visitor_is_sent_to_sign_in_and_shown_nothing_else(page: Page, base_url, path):
    page.goto(base_url + path)
    page.wait_for_url(base_url + SIGN_IN)
    page.wait_for_selector("#password")
    assert page.get_by_role("navigation", name="Administrator").count() == 0
    assert page.get_by_text("Booking list").count() == 0


def test_the_booking_list_renders_nothing_before_the_guard_answers(page: Page, base_url):
    page.route("**/api/admin/me", lambda route: None)  # never answered
    page.goto(base_url + BOOKINGS)
    page.wait_for_load_state("domcontentloaded")
    page.wait_for_timeout(500)
    assert page.locator("h1").count() == 0 and page.locator("header.admin-bar").count() == 0


def test_sign_in_and_the_booking_list_pass_axe_and_fit_every_width(page: Page, base_url):
    open_sign_in(page, base_url)
    a11y.check_axe(page)
    a11y.no_horizontal_scroll(page)
    page.fill("#email", LOGIN["email"])
    page.fill("#password", LOGIN["password"])
    page.get_by_role("button", name="Sign in").click()
    page.get_by_role("heading", level=1, name="Booking list").wait_for()
    a11y.check_axe(page)
    a11y.no_horizontal_scroll(page)


def test_the_password_and_the_token_never_reach_the_logs(page: Page, base_url, stack):
    open_sign_in(page, base_url)
    page.fill("#email", LOGIN["email"])
    page.fill("#password", LOGIN["password"])
    page.get_by_role("button", name="Sign in").click()
    page.get_by_role("heading", level=1, name="Booking list").wait_for()
    token = page.context.cookies()[0]["value"]
    logs = stack.compose("logs", "--no-color").stdout
    assert "POST /api/admin/sign-in" in logs  # the right logs: the access log is on
    assert LOGIN["password"] not in logs
    assert token not in logs


def sign_in_with_mouse(page: Page, base_url: str) -> None:
    open_sign_in(page, base_url)
    page.fill("#email", LOGIN["email"])
    page.fill("#password", LOGIN["password"])
    page.get_by_role("button", name="Sign in").click()
    page.get_by_role("heading", level=1, name="Booking list").wait_for()


def test_sign_in_when_already_signed_in_goes_to_the_booking_list(page: Page, base_url):
    sign_in_with_mouse(page, base_url)
    page.goto(base_url + SIGN_IN)
    page.wait_for_url(base_url + BOOKINGS)
    page.get_by_role("heading", level=1, name="Booking list").wait_for()


def test_an_outage_at_sign_in_shows_the_notice_and_no_error_summary(page: Page, base_url):
    page.route(
        "**/api/admin/sign-in",
        lambda route: route.fulfill(
            status=503, content_type="application/json", body='{"detail": {"error": "try_again"}}'
        ),
    )
    open_sign_in(page, base_url)
    page.fill("#email", LOGIN["email"])
    page.fill("#password", LOGIN["password"])
    page.get_by_role("button", name="Sign in").click()
    notice = page.locator(".notice")
    notice.wait_for()
    assert notice.inner_text().strip() == "Sign-in could not be completed, please try again."
    assert page.locator("[data-error-summary]").count() == 0
    assert page.title() == "Sign in – Saunalöyly"
    assert page.url == base_url + SIGN_IN


def test_a_failed_sign_out_keeps_the_booking_list_and_shows_a_notice(page: Page, base_url):
    sign_in_with_mouse(page, base_url)
    page.route(
        "**/api/admin/sign-out",
        lambda route: route.fulfill(
            status=500, content_type="application/json", body='{"detail": {"error": "internal_error"}}'
        ),
    )
    page.get_by_role("button", name="Sign out").click()
    notice = page.locator(".notice")
    notice.wait_for()
    assert notice.inner_text().strip() == "Sign-out could not be completed, please try again."
    assert page.url == base_url + BOOKINGS
    assert page.get_by_role("heading", level=1, name="Booking list").is_visible()
