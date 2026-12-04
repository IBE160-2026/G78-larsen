"""The Booking list in the browser (FR-16, FR-21, FR-22, FR-23, UX-DR31, UX-DR33, UX-DR37), against the whole stack.

- The Administrator signs in with the keyboard alone and finds a Booking made through the Guest flow in the right
  Session group, with its reference, name, "NOK" total and time of booking (dd.mm.yyyy HH:MM, Venue time).
- Without `?date` the list shows the API's today; "Next day" and "Previous day" move between days with the keyboard
  alone (every key through `a11y.press` / `a11y.tab_to`), and the address keeps the day.
- A raw row whose name is `<script>alert(1)</script>` and whose email holds SQL text is shown as text; no dialog opens.
- The seeded full session (today + 3, 19:00) has the sold-out header with "Seats left 0" and "Sold out" in weight 600;
  the seeded 42-of-44 session (today + 2, 17:30) says "Seats left 2".
- A failed read shows the "please try again" Notice; a malformed typed date shows the Field error.
- The title is "Booking list – Saunalöyly", axe reports no A or AA failure, and nothing scrolls sideways at 1024,
  1366 or 1920 px.
- Story 5.4 (FR-31): every Session group has the "Saunas" table; one with a Private sauna (Löyly) and 9 Seats lists
  the Saunas in Fill order as "7 of 7", "Booked whole · {ref}", "2 of 12" and "0 of 15", in words, passes axe, has
  no tab stop inside the table (only its scroll box, FR-51; the keyboard still reaches "Next day") and does not scroll
  sideways at 1024 px.
  A raw Block on Kajo and an unreleased raw mark on Lumo read "Blocked" and "Private sauna only".
- "Choose from calendar" opens a pop-up month calendar (spec-booking-list-date-picker): a pick, in this month, the
  next or a past one, replaces the address as a typed date does and clears a Field error; the shown day, Escape and
  a click outside close it without navigating; it works with the keyboard alone, passes axe and fits at 200 % zoom.
- The phone check (spec-admin-phone-goal-b): Status comes right after Reference. Cancelled Bookings (raw rows) are
  hidden until "Show cancelled ({n})" is ticked, n being the day's cancelled Bookings ("(0)" on a day with none); a
  group with only cancelled ones then says "No active bookings" and has no Booking table. Ticked with Space (focus
  stays), they come last in their group, muted at 4.5:1 or more, "Cancelled" in italics and nothing struck through,
  the figures unchanged, and axe passes. The choice is kept across days and Outbox and back, starts off again after
  Sign out and a new Sign-in, and still works in the page when `sessionStorage` throws. A Private sauna's name in
  Seats is right-aligned with the numbers and the header. A long email at 320 and 384 px takes two whole lines,
  broken only before its "@", and the page does not scroll sideways.
- "Today" after Previous day and Next day (spec-booking-list-today-link) opens the API's today with the keyboard in
  the same history entry, and the bar's Booking list link then returns to today. Every activation reads the API
  afresh without `?date`: on today it reloads the list with the address and `history.length` unchanged, and past
  the Venue's midnight it lands on the API's new today, not the one the page last knew. It is not rendered before
  the first answer, stays after a failed read only if an earlier answer gave today, and fits at 320 px and 200 % zoom.

The stack runs on the real clock with the sample Bookings of the seed.
"""

from __future__ import annotations

import datetime as dt
import re
import secrets
import time
import uuid
from urllib.parse import urlsplit

import httpx
import psycopg
from playwright.sync_api import Browser, Page, expect

from . import a11y, trust
from .admin import (  # noqa: F401 (fixture)
    BOOKINGS,
    LOGIN,
    SIGN_IN,
    db_url,
    no_throttle,
    open_sign_in,
    show_cancelled,
    type_login,
)
from .guest import book_in_browser, free_windows, open_session

CROCKFORD = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
NBSP = " "


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace(NBSP, " ")).strip()


def today(base_url: str) -> dt.date:
    return dt.date.fromisoformat(
        httpx.get(base_url + "/api/windows", timeout=30, verify=trust.context()).json()["today"]
    )


def dotted(d: dt.date) -> str:
    return d.strftime("%d.%m.%Y")


def sign_in(page: Page, base_url: str) -> None:
    """Sign in with the keyboard alone; the Booking list then shows its date field."""
    open_sign_in(page, base_url)
    type_login(page, LOGIN["password"])
    page.wait_for_url(base_url + BOOKINGS)
    page.locator("#date").wait_for()


def open_day(page: Page, base_url: str, day: dt.date) -> None:
    page.goto(f"{base_url}{BOOKINGS}?date={day.isoformat()}")
    page.get_by_role("heading", level=1, name="Booking list").wait_for()
    page.wait_for_function(
        "d => document.querySelector('#date') && document.querySelector('#date').value === d", arg=dotted(day)
    )
    page.wait_for_load_state("networkidle")


def group(page: Page, start: str, end: str):
    """The Session group whose heading names the session."""
    return page.locator("section.session-group").filter(
        has=page.get_by_role("heading", level=2, name=f"Session {start} to {end}")
    )


def test_a_guest_flow_booking_is_in_the_right_group(page: Page, base_url, browser):
    window = free_windows(base_url)[1]
    guest = browser.new_context(base_url=base_url, ignore_https_errors=True).new_page()
    try:
        open_session(guest, base_url)
        booked = book_in_browser(guest, window, 1, "Marit Solberg")["booking"]
    finally:
        guest.context.close()
    sign_in(page, base_url)
    assert page.title() == "Booking list – Saunalöyly"
    day = dt.date.fromisoformat(window["date"])
    open_day(page, base_url, day)
    start, end = window["start"][11:16], window["end"][11:16]
    g = group(page, start, end)
    assert g.count() == 1
    row = g.locator("tbody tr").filter(has_text=booked["reference"])
    cells = [_norm(c) for c in row.locator("td").all_inner_texts()]
    created = page.evaluate(
        """async (d) => {
        const r = await fetch('/api/admin/bookings?date=' + d, {credentials: 'same-origin'});
        return (await r.json()).windows.flatMap(w => w.bookings);
    }""",
        window["date"],
    )
    stamp = next(b["created_at"] for b in created if b["reference"] == booked["reference"])
    expected_time = f"{stamp[8:10]}.{stamp[5:7]}.{stamp[0:4]} {stamp[11:16]}"
    assert cells == [
        booked["reference"],
        "Active",  # the Status column (Story 4.2), right after Reference (spec-admin-phone-goal-b)
        "Marit Solberg",
        "ingrid@example.com",
        "1",
        "NOK 250",
        expected_time,
    ]
    assert (
        _norm(g.locator(".session-group-figures").inner_text()) == "Seat capacity 44 · Seats booked 1 · Seats left 43"
    )
    # every other session of the day is listed with "No bookings"
    assert page.locator("section.session-group").count() == 8
    assert page.get_by_text("No bookings", exact=True).count() == 7
    a11y.check_axe(page)
    a11y.no_horizontal_scroll(page)


LOYLY, KAJO, LUMO = 2, 3, 4  # the seed's Sauna ids


def _book_whole(page: Page, window: dict, sauna_id: int) -> dict:
    """A Private sauna paid through the API from the page, with its session cookie. Returns the response body."""
    status, body = page.evaluate(
        """async ({body, key}) => {
             const r = await fetch('/api/bookings', {method: 'POST', credentials: 'same-origin',
               headers: {'Content-Type': 'application/json', 'Idempotency-Key': key}, body: JSON.stringify(body)});
             return [r.status, await r.json()];
           }""",
        {
            "body": {
                "kind": "whole",
                "window_id": window["id"],
                "sauna_id": sauna_id,
                "name": "Olav Group",
                "email": "olav@example.com",
            },
            "key": str(uuid.uuid4()),
        },
    )
    assert status == 201, body
    return body


def test_each_session_group_shows_where_seats_are_counted(page: Page, base_url, browser):
    """Story 5.4: Löyly booked whole and 9 Seats booked in one session read [7, —, 2, 0] (catalogue B5)."""
    window = free_windows(base_url)[2]
    guest = browser.new_context(base_url=base_url, ignore_https_errors=True).new_page()
    try:
        open_session(guest, base_url)
        reference = _book_whole(guest, window, LOYLY)["booking"]["reference"]
        book_in_browser(guest, window, 9, "Marit Solberg")
    finally:
        guest.context.close()
    sign_in(page, base_url)
    open_day(page, base_url, dt.date.fromisoformat(window["date"]))
    start, end = window["start"][11:16], window["end"][11:16]
    g = group(page, start, end)
    table = g.get_by_role("table", name=f"Saunas in the session {start} to {end}")
    expect(table).to_have_count(1)
    assert [_norm(t) for t in table.get_by_role("columnheader").all_inner_texts()] == ["Sauna", "Seats counted"]
    assert [_norm(t) for t in table.get_by_role("rowheader").all_inner_texts()] == ["Rauha", "Löyly", "Kajo", "Lumo"]
    assert [_norm(t) for t in table.locator("tbody td").all_inner_texts()] == [
        "7 of 7",
        f"Booked whole · {reference}",
        "2 of 12",
        "0 of 15",
    ]
    assert _norm(g.locator(".session-group-figures").inner_text()) == (
        "Seat capacity 34 · Seats booked 9 · Seats left 25"
    )
    # the table sits after the figures line and before the Booking table
    order = g.evaluate("""el => [...el.querySelectorAll('.session-group-figures, table')].map(
        n => n.classList.contains('placement-table') ? 'saunas' : n.tagName === 'TABLE' ? 'bookings' : 'figures')""")
    assert order == ["figures", "saunas", "bookings"]
    # every Session group of the day has it, an empty one too
    assert page.locator("section.session-group").count() == 8
    assert page.locator("section.session-group table.placement-table").count() == 8
    empty = page.locator("section.session-group").filter(has=page.locator(".session-group-none")).first
    assert [_norm(t) for t in empty.locator("table.placement-table tbody td").all_inner_texts()] == [
        "0 of 7",
        "0 of 10",
        "0 of 12",
        "0 of 15",
    ]
    assert table.locator("a, button, input, [tabindex]").count() == 0  # none inside (the box is one, FR-51)
    a11y.check_axe(page)
    page.locator("#date").focus()
    a11y.tab_to(page, page.get_by_role("link", name="Next day"))
    a11y.no_horizontal_scroll(page)
    # the Private sauna's name in Seats is right-aligned like the numbers and the header (spec-admin-phone-goal-b)
    bookings = g.get_by_role("table", name=f"Bookings in the session {start} to {end}")
    whole = bookings.locator("tr.booking-row").filter(has_text=reference).locator("td").nth(4)
    seats = bookings.locator("tr.booking-row").filter(has_text="Marit Solberg").locator("td").nth(4)
    header = bookings.get_by_role("columnheader", name="Seats")
    assert _norm(whole.inner_text()) == "Löyly" and _norm(seats.inner_text()) == "9"
    ends = [_text_right(x) for x in (header, whole, seats)]
    assert max(ends) - min(ends) < 1, ends


def test_blocked_and_private_sauna_only_are_said_in_words(page: Page, base_url, stack):
    """Story 5.4: a raw Block on Kajo and an unreleased raw mark on Lumo (the module cleanup deletes both)."""
    window = free_windows(base_url)[3]
    with psycopg.connect(db_url(stack)) as c:
        c.execute(
            "INSERT INTO blocks (sauna_id, during) SELECT %s, during FROM windows WHERE id = %s", (KAJO, window["id"])
        )
        c.execute("INSERT INTO marks (window_id, sauna_id) VALUES (%s, %s)", (window["id"], LUMO))
    sign_in(page, base_url)
    open_day(page, base_url, dt.date.fromisoformat(window["date"]))
    start, end = window["start"][11:16], window["end"][11:16]
    table = group(page, start, end).get_by_role("table", name=f"Saunas in the session {start} to {end}")
    assert [_norm(t) for t in table.get_by_role("rowheader").all_inner_texts()] == ["Rauha", "Löyly", "Kajo", "Lumo"]
    assert [_norm(t) for t in table.locator("tbody td").all_inner_texts()] == [
        "0 of 7",
        "0 of 10",
        "Blocked",
        "Private sauna only",
    ]
    a11y.check_axe(page)


def test_previous_and_next_day_with_the_keyboard_alone(page: Page, base_url):
    now = today(base_url)
    sign_in(page, base_url)
    assert page.url == base_url + BOOKINGS
    page.wait_for_function("d => document.querySelector('#date').value === d", arg=dotted(now))

    a11y.tab_to(page, page.get_by_role("link", name="Next day"))
    a11y.press(page, "Enter")
    nxt = now + dt.timedelta(days=1)
    page.wait_for_url(f"{base_url}{BOOKINGS}?date={nxt.isoformat()}")
    page.wait_for_function("d => document.querySelector('#date').value === d", arg=dotted(nxt))
    # the seeded Booking of today + 1 (14:30, 2 Seats)
    g = group(page, "14:30", "16:00")
    g.get_by_text("Ingrid Berg", exact=True).wait_for()

    a11y.press(page, "Shift+Tab")
    assert page.get_by_role("link", name="Previous day").evaluate("el => el === document.activeElement")
    a11y.press(page, "Enter")
    page.wait_for_url(f"{base_url}{BOOKINGS}?date={now.isoformat()}")
    page.wait_for_function("d => document.querySelector('#date').value === d", arg=dotted(now))

    # typing a date commits on Enter and replaces the address; a malformed one shows the Field error
    field = page.locator("#date")
    a11y.press(page, "Shift+Tab")  # Previous day kept focus; "Choose from calendar" is the stop before it
    assert page.get_by_role("button", name="Choose from calendar").evaluate("el => el === document.activeElement")
    a11y.press(page, "Shift+Tab")  # and the field the one before that
    assert field.evaluate("el => el === document.activeElement")
    a11y.press(page, "Control+A")
    page.keyboard.type(dotted(now + dt.timedelta(days=3)))
    a11y.press(page, "Enter")
    page.wait_for_url(f"{base_url}{BOOKINGS}?date={(now + dt.timedelta(days=3)).isoformat()}")
    a11y.press(page, "Control+A")
    page.keyboard.type("2026-1-1")
    a11y.press(page, "Enter")
    assert _norm(page.locator(".field-error").inner_text()) == "Enter the date as dd.mm.yyyy"
    assert field.get_attribute("aria-invalid") == "true"

    # reload keeps the day
    page.reload()
    page.wait_for_function(
        "d => document.querySelector('#date') && document.querySelector('#date').value === d",
        arg=dotted(now + dt.timedelta(days=3)),
    )


def test_the_seeded_sessions_match_book_seats_and_the_full_one_is_sold_out(page: Page, base_url):
    now = today(base_url)
    sign_in(page, base_url)
    open_day(page, base_url, now + dt.timedelta(days=2))
    almost = group(page, "17:30", "19:00")
    assert (
        _norm(almost.locator(".session-group-figures").inner_text())
        == "Seat capacity 44 · Seats booked 42 · Seats left 2"
    )
    open_day(page, base_url, now + dt.timedelta(days=3))
    full = group(page, "19:00", "20:30")
    assert "session-group-full" in full.get_attribute("class")
    header = full.locator(".session-group-header")
    assert header.evaluate("el => getComputedStyle(el).backgroundColor") == "rgb(228, 235, 236)"  # unavailable
    strong = header.locator("strong")
    assert [_norm(t) for t in strong.all_inner_texts()] == ["Seats left 0", "Sold out"]
    assert strong.evaluate_all("els => els.map(e => getComputedStyle(e).fontWeight)") == ["600", "600"]
    a11y.check_axe(page)
    a11y.no_horizontal_scroll(page)


def test_the_booking_table_scrolls_in_its_own_box_with_the_keyboard_at_320(page: Page, base_url):
    """FR-51, WCAG 1.4.10: at 320 x 640 the Booking table's region is reached with Tab and scrolled with ArrowRight;
    the box scrolls, the page does not."""
    page.set_viewport_size({"width": 320, "height": 640})
    sign_in(page, base_url)
    open_day(page, base_url, today(base_url) + dt.timedelta(days=3))  # the seeded full session has Bookings
    region = page.get_by_role("region", name="Bookings in the session 19:00 to 20:30")
    # the scroll hint: the box overflows, and its background is the edge shadows (fixed) under covers that scroll
    # with the content (local), so a shadow shows wherever more of the table lies beyond the edge
    assert region.evaluate("el => el.scrollWidth > el.clientWidth")
    attachment = region.evaluate("el => getComputedStyle(el).backgroundAttachment")
    assert attachment == "local, local, scroll, scroll", attachment
    assert region.evaluate("el => getComputedStyle(el).backgroundImage").count("gradient(") == 4
    # an email breaks only before its "@" (a <wbr> between two parts that never break), never mid-name or mid-domain:
    # where it takes two lines, the second starts with the "@" at the cell's left edge
    cells = region.locator("td.col-email")
    assert cells.count() >= 1
    for i in range(cells.count()):
        lines = _email_lines(cells.nth(i))
        assert lines["partLines"] == [1, 1] and lines["lines"] <= 2, lines
        assert lines["lines"] == 1 or lines["atAtLineStart"], lines
    a11y.tab_to(page, region)
    a11y.press(page, "ArrowRight")
    page.wait_for_function("el => el.scrollLeft > 0", arg=region.element_handle(), timeout=3000)
    assert region.evaluate("el => el.scrollLeft") > 0
    assert page.evaluate("window.scrollX") == 0


def _text_right(cell) -> float:
    """The right edge of a cell's text."""
    return cell.evaluate("""el => {
        const r = document.createRange(); r.selectNodeContents(el);
        return Math.max(...[...r.getClientRects()].map(x => x.right));
    }""")


def _email_lines(td) -> dict:
    """How an Email cell is laid out: its parts, the lines each part and the cell take, and whether the "@" part
    starts at the cell's left edge."""
    return td.evaluate("""td => {
        const lines = el => {
            const r = document.createRange(); r.selectNodeContents(el);
            return new Set([...r.getClientRects()].filter(x => x.width > 0).map(x => Math.round(x.top))).size;
        };
        const parts = [...td.querySelectorAll('.email-part')];
        const left = td.getBoundingClientRect().left + parseFloat(getComputedStyle(td).paddingLeft);
        return {parts: parts.map(p => p.textContent), partLines: parts.map(lines), lines: lines(td),
                atAtLineStart: parts.length === 2 && Math.abs(parts[1].getBoundingClientRect().left - left) < 2};
    }""")


def test_hostile_text_is_shown_as_text(page: Page, base_url, stack):
    day = today(base_url) + dt.timedelta(days=4)
    ws = httpx.get(
        base_url + "/api/windows", params={"date": day.isoformat()}, timeout=30, verify=trust.context()
    ).json()["windows"]
    window = ws[0]
    name, email = "<script>alert(1)</script>", "x'); DROP TABLE bookings; --"
    reference = "".join(secrets.choice(CROCKFORD) for _ in range(8))
    with psycopg.connect(db_url(stack)) as c:
        c.execute(
            "INSERT INTO bookings (window_id, seats, reference, name, email, price_per_seat_ore, total_ore) "
            "VALUES (%s, 1, %s, %s, %s, 25000, 25000)",
            (window["id"], reference, name, email),
        )
    dialogs = []
    page.on("dialog", lambda d: (dialogs.append(d.message), d.dismiss()))
    sign_in(page, base_url)
    open_day(page, base_url, day)
    row = page.locator("tbody tr").filter(has_text=reference)
    cells = row.locator("td").all_inner_texts()
    assert cells[2] == name and cells[3] == email
    assert page.locator("table script").count() == 0
    page.wait_for_timeout(300)
    assert dialogs == []


def test_a_failed_read_shows_the_notice(page: Page, base_url):
    sign_in(page, base_url)
    page.route(
        "**/api/admin/bookings*",
        lambda route: route.fulfill(
            status=500, content_type="application/json", body='{"detail": {"error": "internal_error"}}'
        ),
    )
    page.goto(f"{base_url}{BOOKINGS}?date={today(base_url).isoformat()}")
    notice = page.locator(".notice")
    notice.wait_for()
    assert _norm(notice.inner_text()) == "The booking list could not be loaded, please try again."
    assert page.locator("section.session-group").count() == 0


def test_a_401_on_the_read_goes_to_sign_in(page: Page, base_url):
    sign_in(page, base_url)
    page.route(
        "**/api/admin/bookings*",
        lambda route: route.fulfill(
            status=401, content_type="application/json", body='{"detail": {"error": "not_signed_in"}}'
        ),
    )
    page.goto(f"{base_url}{BOOKINGS}?date={today(base_url).isoformat()}")
    page.wait_for_url(base_url + SIGN_IN)
    page.wait_for_selector("#password")
    assert page.get_by_text("please try again").count() == 0


def test_an_impossible_date_in_the_address_shows_today(page: Page, base_url):
    now = today(base_url)
    sign_in(page, base_url)
    page.goto(f"{base_url}{BOOKINGS}?date=2026-02-30")
    page.wait_for_function(
        "d => document.querySelector('#date') && document.querySelector('#date').value === d", arg=dotted(now)
    )
    assert page.locator(".notice").count() == 0


def test_a_date_with_no_sessions(page: Page, base_url):
    sign_in(page, base_url)
    open_day(page, base_url, today(base_url) + dt.timedelta(days=400))
    assert page.get_by_text("No sessions on this day", exact=True).is_visible()
    assert page.locator("section.session-group").count() == 0


# ------------------------------------------------------------- the pop-up calendar (spec-booking-list-date-picker)

SHOWN = dt.date(2026, 11, 26)  # any date works: the Booking list is not bound by the booking rules


def toggle(page: Page):
    return page.get_by_role("button", name="Choose from calendar")


def popup(page: Page):
    return page.locator(".date-pop")


def open_popup(page: Page) -> None:
    toggle(page).click()
    popup(page).wait_for()


def day_button(page: Page, d: dt.date):
    return popup(page).get_by_role("button", name=f"{d.day} {d.strftime('%B')} {d.year}", exact=True)


def assert_under_its_weekday(page: Page, d: dt.date) -> None:
    """Day `d` sits in the column of its weekday heading (the leading blank cells are right)."""
    head = page.locator(".date-pop .cal-weekdays span").nth(d.weekday()).bounding_box()
    cell = day_button(page, d).bounding_box()
    assert abs(head["x"] - cell["x"]) < 1, (d, head, cell)


def assert_on_one_line(page: Page, locator) -> None:
    """The month line's text is never broken over two lines in the pop-up."""
    lines = locator.evaluate("""el => {
        const r = document.createRange(); r.selectNodeContents(el);
        return new Set([...r.getClientRects()].map(c => Math.round(c.top))).size;
    }""")
    assert lines == 1, (locator, lines)


def focused(locator) -> bool:
    return locator.evaluate("el => el === document.activeElement")


def wait_for_day(page: Page, base_url: str, d: dt.date) -> None:
    page.wait_for_url(f"{base_url}{BOOKINGS}?date={d.isoformat()}")
    page.wait_for_function("d => document.querySelector('#date').value === d", arg=dotted(d))


def test_pick_a_day_from_the_calendar(page: Page, base_url):
    sign_in(page, base_url)
    open_day(page, base_url, SHOWN)
    assert toggle(page).get_attribute("aria-expanded") == "false"
    open_popup(page)
    assert toggle(page).get_attribute("aria-expanded") == "true"
    group_ = page.get_by_role("group", name="Pick a day, November 2026")
    assert group_.count() == 1
    shown = day_button(page, SHOWN)
    assert shown.get_attribute("aria-current") == "date"
    assert shown.evaluate("el => el === document.activeElement")  # focus goes to the shown day
    assert popup(page).get_by_role("button").filter(has_not_text="month").count() == 30
    box = shown.bounding_box()
    assert box["width"] >= 24 and box["height"] >= 24
    assert_under_its_weekday(page, dt.date(2026, 11, 1))  # a Sunday
    assert_on_one_line(page, popup(page).locator(".cal-month"))
    assert_on_one_line(page, popup(page).get_by_role("button", name="Previous month"))
    assert_on_one_line(page, popup(page).get_by_role("button", name="Next month"))
    assert_under_its_weekday(page, SHOWN)  # a Thursday
    a11y.check_axe(page)
    a11y.no_horizontal_scroll(page)

    day_button(page, dt.date(2026, 11, 3)).click()
    wait_for_day(page, base_url, dt.date(2026, 11, 3))
    expect(popup(page)).to_have_count(0)
    assert toggle(page).get_attribute("aria-expanded") == "false"


def test_pick_a_day_in_the_next_month(page: Page, base_url):
    sign_in(page, base_url)
    open_day(page, base_url, SHOWN)
    open_popup(page)
    popup(page).get_by_role("button", name="Next month").click()
    page.get_by_role("group", name="Pick a day, December 2026").wait_for()
    assert_under_its_weekday(page, dt.date(2026, 12, 1))  # a Tuesday
    day_button(page, dt.date(2026, 12, 5)).click()
    wait_for_day(page, base_url, dt.date(2026, 12, 5))
    expect(popup(page)).to_have_count(0)
    assert toggle(page).get_attribute("aria-expanded") == "false"
    assert focused(toggle(page))


def test_past_months_can_be_picked(page: Page, base_url):
    sign_in(page, base_url)
    open_day(page, base_url, SHOWN)
    open_popup(page)
    back = popup(page).get_by_role("button", name="Previous month")
    back.click()
    page.get_by_role("group", name="Pick a day, October 2026").wait_for()
    assert popup(page).locator(".cal-pick").count() == 31
    assert_under_its_weekday(page, dt.date(2026, 10, 1))  # a Thursday
    back.click()
    page.get_by_role("group", name="Pick a day, September 2026").wait_for()
    assert_under_its_weekday(page, dt.date(2026, 9, 1))  # a Tuesday
    days = popup(page).locator(".cal-pick")
    assert days.count() == 30
    assert all(days.nth(i).is_enabled() for i in range(30))
    day_button(page, dt.date(2026, 9, 1)).click()
    wait_for_day(page, base_url, dt.date(2026, 9, 1))


def test_the_shown_day_closes_without_navigating(page: Page, base_url):
    sign_in(page, base_url)
    open_day(page, base_url, SHOWN)
    before = page.url
    open_popup(page)
    day_button(page, SHOWN).click()
    expect(popup(page)).to_have_count(0)
    page.wait_for_load_state("networkidle")
    assert page.url == before
    assert page.locator("#date").input_value() == dotted(SHOWN)


def test_escape_and_a_click_outside_close_without_navigating(page: Page, base_url):
    sign_in(page, base_url)
    open_day(page, base_url, SHOWN)
    before = page.url
    open_popup(page)
    a11y.press(page, "Escape")
    expect(popup(page)).to_have_count(0)
    assert toggle(page).evaluate("el => el === document.activeElement")  # Escape returns focus to the toggle

    open_popup(page)
    page.get_by_role("heading", level=1, name="Booking list").click()
    expect(popup(page)).to_have_count(0)
    assert page.url == before

    # moving to another month and closing without a pick: it reopens on the shown month, focus on the shown day
    open_popup(page)
    popup(page).get_by_role("button", name="Next month").click()
    page.get_by_role("group", name="Pick a day, December 2026").wait_for()
    a11y.press(page, "Escape")
    expect(popup(page)).to_have_count(0)
    open_popup(page)
    page.get_by_role("group", name="Pick a day, November 2026").wait_for()
    assert focused(day_button(page, SHOWN))

    # the toggle closes it again
    toggle(page).click()
    expect(popup(page)).to_have_count(0)
    assert toggle(page).get_attribute("aria-expanded") == "false"
    assert page.url == before


def test_tab_out_of_the_calendar_closes_it(page: Page, base_url):
    sign_in(page, base_url)
    open_day(page, base_url, SHOWN)
    a11y.tab_to(page, toggle(page))
    a11y.press(page, "Enter")
    popup(page).wait_for()
    a11y.tab_to(page, page.get_by_role("link", name="Previous day"))  # past the last day of the month
    expect(popup(page)).to_have_count(0)
    assert toggle(page).get_attribute("aria-expanded") == "false"


def test_a_typed_date_in_another_month_then_the_toggle(page: Page, base_url):
    """The click on the toggle commits the typed date (blur); the calendar follows it and focus is on the new day."""
    sign_in(page, base_url)
    open_day(page, base_url, SHOWN)
    page.locator("#date").fill("10.01.2027")
    toggle(page).click()
    wait_for_day(page, base_url, dt.date(2027, 1, 10))
    page.get_by_role("group", name="Pick a day, January 2027").wait_for()
    target = day_button(page, dt.date(2027, 1, 10))
    page.wait_for_function("el => el === document.activeElement", arg=target.element_handle())
    assert target.get_attribute("aria-current") == "date"


def test_a_pick_clears_the_field_error(page: Page, base_url):
    sign_in(page, base_url)
    open_day(page, base_url, SHOWN)
    field = page.locator("#date")
    field.fill("32.13.2026")
    field.press("Enter")
    assert _norm(page.locator(".field-error").inner_text()) == "Enter the date as dd.mm.yyyy"
    open_popup(page)
    day_button(page, dt.date(2026, 11, 4)).click()
    wait_for_day(page, base_url, dt.date(2026, 11, 4))
    expect(page.locator(".field-error")).to_have_count(0)
    assert field.get_attribute("aria-invalid") is None

    # picking the shown day also clears the error and puts the shown date back in the field, without moving
    before = page.url
    field.fill("2026-1-1")
    field.press("Enter")
    assert _norm(page.locator(".field-error").inner_text()) == "Enter the date as dd.mm.yyyy"
    open_popup(page)
    day_button(page, dt.date(2026, 11, 4)).click()
    expect(page.locator(".field-error")).to_have_count(0)
    assert field.get_attribute("aria-invalid") is None
    assert field.input_value() == "04.11.2026"
    assert page.url == before


def test_pick_a_day_with_the_keyboard_alone(page: Page, base_url):
    sign_in(page, base_url)
    open_day(page, base_url, SHOWN)
    a11y.tab_to(page, toggle(page))
    a11y.press(page, "Enter")
    popup(page).wait_for()
    assert day_button(page, SHOWN).evaluate("el => el === document.activeElement")
    a11y.press(page, "Tab")
    nxt = dt.date(2026, 11, 27)
    assert day_button(page, nxt).evaluate("el => el === document.activeElement")
    a11y.press(page, "Enter")
    wait_for_day(page, base_url, nxt)
    assert toggle(page).evaluate("el => el === document.activeElement")  # focus never drops to the page


def test_the_calendar_fits_at_200_percent_zoom(browser: Browser, base_url):
    with a11y.zoomed(browser, 1280, 800) as page:
        sign_in(page, base_url)
        open_day(page, base_url, SHOWN)
        open_popup(page)
        pop = popup(page)
        pop.scroll_into_view_if_needed()
        box, view = pop.bounding_box(), page.viewport_size
        assert box["x"] >= 0 and box["x"] + box["width"] <= view["width"], (box, view)
        assert box["y"] >= 0 and box["y"] + box["height"] <= view["height"], (box, view)
        scroll, client = page.evaluate(
            "() => [document.documentElement.scrollWidth, document.documentElement.clientWidth]"
        )
        assert scroll <= client, (scroll, client)


# ------------------------------------------------------------- the phone check (spec-admin-phone-goal-b)

STORE = "admin:show-cancelled"
LONG_EMAIL = "fredrikkelangtnavnkjempelangeposttestidag@testepost.no"
# the contrast of an element's text with the first background behind it (WCAG 2.2 relative luminance)
CONTRAST = """el => {
    const rgb = s => s.match(/[\\d.]+/g).slice(0, 3).map(Number);
    const lum = c => {
        const [r, g, b] = c.map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; });
        return 0.2126 * r + 0.7152 * g + 0.0722 * b;
    };
    let n = el, bg = null;
    while (n && !bg) {
        const c = getComputedStyle(n).backgroundColor;
        if (c && c !== 'transparent' && !/rgba\\(.*,\\s*0\\)$/.test(c)) bg = c;
        n = n.parentElement;
    }
    const [a, b] = [lum(rgb(getComputedStyle(el).color)), lum(rgb(bg || 'rgb(255, 255, 255)'))].sort((x, y) => y - x);
    return (a + 0.05) / (b + 0.05);
}"""


def _insert(
    c, window: dict, name: str, *, cancelled: bool = False, minutes_ago: int = 0, email: str = "guest@example.com"
) -> str:
    """A raw one-Seat Booking in the Window; a cancelled one is cancelled by the Guest for a Voucher. Returns its
    reference (the module cleanup deletes it)."""
    reference = "".join(secrets.choice(CROCKFORD) for _ in range(8))
    c.execute(
        "INSERT INTO bookings (window_id, seats, reference, name, email, price_per_seat_ore, total_ore, created_at, "
        "status, cancelled_at, cancel_cause, cancel_remedy) "
        "VALUES (%s, 1, %s, %s, %s, 25000, 25000, app_now() - make_interval(mins => %s), %s, "
        "CASE WHEN %s THEN app_now() END, CASE WHEN %s THEN 'guest' END, CASE WHEN %s THEN 'voucher' END)",
        (
            window["id"],
            reference,
            name,
            email,
            minutes_ago,
            "cancelled" if cancelled else "active",
            cancelled,
            cancelled,
            cancelled,
        ),
    )
    return reference


def show_box(page: Page):
    return page.get_by_role("checkbox", name=re.compile(r"^Show cancelled \(\d+\)$"))


def bookings_table(g):
    return g.locator("table.booking-table:not(.placement-table)")


def test_cancelled_bookings_are_hidden_until_shown(page: Page, base_url, stack):
    """Matrix rows Default, Toggle on, Kept, All cancelled and None cancelled."""
    windows = free_windows(base_url)
    day = dt.date.fromisoformat(windows[0]["date"])
    sign_in(page, base_url)
    open_day(page, base_url, day)
    # None cancelled: "(0)", unticked, and the box sits under Previous day and Next day
    box = show_box(page)
    assert _norm(page.locator("label.show-cancelled").inner_text()) == "Show cancelled (0)"
    assert not box.is_checked()
    links = page.locator(".date-bar-links").bounding_box()
    assert box.bounding_box()["y"] >= links["y"] + links["height"] - 1

    mixed, only = windows[4], windows[5]
    with psycopg.connect(db_url(stack)) as c:
        # the cancelled one is the oldest, so "last in its group" is the page's doing, not the API's order
        gone = _insert(c, mixed, "Cancelled Early", cancelled=True, minutes_ago=90)
        for i in range(3):
            _insert(c, mixed, f"Active {i}", minutes_ago=60 - i)
        _insert(c, only, "Only Cancelled", cancelled=True)
    open_day(page, base_url, day)
    mixed_g = group(page, mixed["start"][11:16], mixed["end"][11:16])
    only_g = group(page, only["start"][11:16], only["end"][11:16])
    figures = [_norm(g.locator(".session-group-figures").inner_text()) for g in (mixed_g, only_g)]
    assert figures == [
        "Seat capacity 44 · Seats booked 3 · Seats left 41",
        "Seat capacity 44 · Seats booked 0 · Seats left 44",
    ]

    # Default: only the active ones, the box "(2)" unticked; the all-cancelled group says so, with no Booking table
    assert _norm(page.locator("label.show-cancelled").inner_text()) == "Show cancelled (2)"
    assert not box.is_checked()
    rows = bookings_table(mixed_g).locator("tr.booking-row")
    assert [_norm(t) for t in rows.locator("td:nth-child(3)").all_inner_texts()] == ["Active 0", "Active 1", "Active 2"]
    assert _norm(only_g.locator(".session-group-none").inner_text()) == "No active bookings"
    assert bookings_table(only_g).count() == 0
    assert page.locator("tr.booking-cancelled").count() == 0
    a11y.check_axe(page)

    # Toggle on, with the keyboard alone: Space ticks it and focus stays on it; no address change
    before = page.url
    a11y.tab_to(page, box)
    a11y.press(page, "Space")
    expect(box).to_be_checked()
    assert box.evaluate("el => el === document.activeElement")
    assert page.url == before
    assert [_norm(t) for t in rows.locator("td:nth-child(3)").all_inner_texts()] == [
        "Active 0",
        "Active 1",
        "Active 2",
        "Cancelled Early",
    ]
    last = rows.last
    assert _norm(last.locator("td").first.inner_text()) == gone
    assert "booking-cancelled" in last.get_attribute("class")
    status = last.locator("td").nth(1)
    text = _norm(status.inner_text())
    assert re.fullmatch(r"Cancelled \d\d\.\d\d\.\d{4} \d\d:\d\d · Guest · Voucher", text), text
    assert _norm(status.locator("em").inner_text()) == "Cancelled"
    assert status.locator("em").evaluate("el => getComputedStyle(el).fontStyle") == "italic"
    for cell in last.locator("td").all():
        assert cell.evaluate("el => getComputedStyle(el).textDecorationLine") == "none"
        assert cell.evaluate(CONTRAST) >= 4.5
    assert last.locator("td").first.evaluate("el => getComputedStyle(el).color") == "rgb(76, 93, 102)"  # muted
    active_color = rows.first.locator("td").first.evaluate("el => getComputedStyle(el).color")
    assert active_color == "rgb(38, 53, 61)"  # text: the cancelled row is the greyer one
    assert only_g.locator(".session-group-none").count() == 0
    assert bookings_table(only_g).locator("tr.booking-row").count() == 1
    # the figures never change with the toggle
    assert [_norm(g.locator(".session-group-figures").inner_text()) for g in (mixed_g, only_g)] == figures
    a11y.check_axe(page)
    a11y.no_horizontal_scroll(page)

    # Kept: across days, and Outbox and back
    page.get_by_role("link", name="Next day").click()
    wait_for_day(page, base_url, day + dt.timedelta(days=1))
    expect(show_box(page)).to_be_checked()
    page.get_by_role("link", name="Previous day").click()
    wait_for_day(page, base_url, day)
    expect(show_box(page)).to_be_checked()
    expect(bookings_table(only_g).locator("tr.booking-row")).to_have_count(1)
    nav = page.get_by_role("navigation", name="Administrator")
    nav.get_by_role("link", name="Outbox").click()
    page.get_by_role("heading", level=1, name="Outbox").wait_for()
    nav.get_by_role("link", name="Booking list").click()
    page.get_by_role("heading", level=1, name="Booking list").wait_for()
    expect(show_box(page)).to_be_checked()

    # and unticking hides them again
    show_box(page).uncheck()
    assert page.evaluate(f"sessionStorage.getItem('{STORE}')") == "false"
    open_day(page, base_url, day)
    expect(show_box(page)).not_to_be_checked()
    assert page.locator("tr.booking-cancelled").count() == 0


def test_show_cancelled_starts_off_again_after_sign_out_and_sign_in(page: Page, base_url):
    """Matrix row Reset: Sign out forgets the choice, and so does a new Sign-in."""
    sign_in(page, base_url)
    show_cancelled(page)
    assert page.evaluate(f"sessionStorage.getItem('{STORE}')") == "true"
    page.get_by_role("navigation", name="Administrator").get_by_role("button", name="Sign out").click()
    page.wait_for_url(base_url + SIGN_IN)
    page.wait_for_selector("#password")
    assert page.evaluate(f"sessionStorage.getItem('{STORE}')") is None
    sign_in(page, base_url)
    expect(show_box(page)).not_to_be_checked()

    # a choice left in the tab before Sign-in (a sign-in that expired, then a new one) is forgotten too
    page.evaluate(f"sessionStorage.setItem('{STORE}', 'true')")
    open_sign_in(page, base_url)
    page.wait_for_url(base_url + BOOKINGS)  # already signed in: the choice is kept
    expect(show_box(page)).to_be_checked()
    page.get_by_role("navigation", name="Administrator").get_by_role("button", name="Sign out").click()
    page.wait_for_url(base_url + SIGN_IN)
    page.wait_for_selector("#password")
    page.evaluate(f"sessionStorage.setItem('{STORE}', 'true')")
    sign_in(page, base_url)
    expect(show_box(page)).not_to_be_checked()
    assert page.evaluate(f"sessionStorage.getItem('{STORE}')") is None


def test_show_cancelled_works_when_storage_is_blocked(browser: Browser, base_url):
    """Matrix row Storage blocked: `sessionStorage` throws; the box starts unticked and still works in the page."""
    context = browser.new_context(base_url=base_url, ignore_https_errors=True)
    context.add_init_script(
        "Object.defineProperty(window, 'sessionStorage', {configurable: true, "
        "get() { throw new DOMException('blocked', 'SecurityError'); }});"
    )
    page = context.new_page()
    try:
        sign_in(page, base_url)
        box = show_box(page)
        expect(box).not_to_be_checked()
        box.check()
        expect(box).to_be_checked()
        page.get_by_role("link", name="Next day").click()
        page.wait_for_url(re.compile(r".*\?date=\d{4}-\d\d-\d\d$"))
        next_day = page.url
        expect(show_box(page)).to_be_checked()
        # the list is mounted again (Outbox and back): the choice and the last day in memory are kept
        nav = page.get_by_role("navigation", name="Administrator")
        nav.get_by_role("link", name="Outbox").click()
        page.get_by_role("heading", level=1, name="Outbox").wait_for()
        nav.get_by_role("link", name="Booking list").click()
        page.wait_for_url(next_day)
        page.get_by_role("heading", level=1, name="Booking list").wait_for()
        expect(show_box(page)).to_be_checked()
        show_box(page).uncheck()
        expect(show_box(page)).not_to_be_checked()
    finally:
        context.close()


def test_a_long_email_breaks_only_before_its_at_on_a_phone(page: Page, base_url, stack):
    """Matrix row Long email: two whole lines in the Booking table at 320 and 384 px; the table scrolls in its own
    box and the page never sideways."""
    window = free_windows(base_url)[6]
    with psycopg.connect(db_url(stack)) as c:
        reference = _insert(c, window, "Fredrikke Lang", email=LONG_EMAIL)
    sign_in(page, base_url)
    for width in (320, 384):
        page.set_viewport_size({"width": width, "height": 640})
        open_day(page, base_url, dt.date.fromisoformat(window["date"]))
        g = group(page, window["start"][11:16], window["end"][11:16])
        cell = bookings_table(g).locator("tr.booking-row").filter(has_text=reference).locator("td.col-email")
        lines = _email_lines(cell)
        assert lines == {
            "parts": ["fredrikkelangtnavnkjempelangeposttestidag", "@testepost.no"],
            "partLines": [1, 1],
            "lines": 2,
            "atAtLineStart": True,
        }, (width, lines)
        a11y.no_horizontal_scroll(page)


# ------------------------------------------------------------- the Today link (spec-booking-list-today-link)

DATE_LINKS = ["Previous day", "Next day", "Today"]


def date_links(page: Page) -> list[str]:
    return [_norm(t) for t in page.locator(".date-bar-links a").all_inner_texts()]


def today_link(page: Page):
    return page.get_by_role("link", name="Today", exact=True)


def is_today_read(request) -> bool:
    """The list's read without `?date`: the API's own today."""
    url = urlsplit(request.url)
    return url.path == "/api/admin/bookings" and url.query == ""


def a_list_is_shown(page: Page) -> None:
    """The day's answer is on screen: a Session group, or "No sessions on this day"."""
    page.locator("section.session-group, .session-groups-none").first.wait_for()


def test_today_from_another_day_with_the_keyboard_alone(page: Page, base_url):
    """Matrix row Other day: "Today" after Previous day and Next day opens the API's today in the same history entry
    (AD-27); the bar's Booking list link then returns to today (B2), where "Today" is still shown."""
    now = today(base_url)
    nxt = now + dt.timedelta(days=1)
    sign_in(page, base_url)
    open_day(page, base_url, nxt)
    g = group(page, "14:30", "16:00")  # the seeded Booking of today + 1
    g.get_by_text("Ingrid Berg", exact=True).wait_for()
    assert date_links(page) == DATE_LINKS
    link = today_link(page)
    assert link.get_attribute("href") == f"{BOOKINGS}?date={now.isoformat()}"
    entries = page.evaluate("history.length")

    a11y.tab_to(page, link)
    reads = []
    page.on("request", lambda r: reads.append(urlsplit(r.url)))
    with page.expect_request(is_today_read):
        a11y.press(page, "Enter")
    wait_for_day(page, base_url, now)
    page.wait_for_load_state("networkidle")
    a_list_is_shown(page)
    # the Today answer is shown as it is: the address it replaces is not read a second time
    assert not [u for u in reads if u.path == "/api/admin/bookings" and u.query == f"date={now.isoformat()}"], reads
    expect(page.get_by_text("Ingrid Berg", exact=True)).to_have_count(0)
    assert page.locator(".notice").count() == 0
    assert page.evaluate("history.length") == entries
    assert page.evaluate("sessionStorage.getItem('admin:last-day')") == now.isoformat()

    # Outbox and back through the bar's Booking list: today (B2's last day), and Today is still there
    nav = page.get_by_role("navigation", name="Administrator")
    nav.get_by_role("link", name="Outbox").click()
    page.get_by_role("heading", level=1, name="Outbox").wait_for()
    nav.get_by_role("link", name="Booking list").click()
    page.get_by_role("heading", level=1, name="Booking list").wait_for()
    page.locator("#date").wait_for()
    wait_for_day(page, base_url, now)
    page.wait_for_load_state("networkidle")
    a_list_is_shown(page)
    expect(page.locator(".date-bar-links a")).to_have_text(DATE_LINKS)
    assert today_link(page).get_attribute("href") == f"{BOOKINGS}?date={now.isoformat()}"
    assert page.evaluate("history.length") == entries
    a11y.check_axe(page)


def test_today_on_today_reads_the_api_again(page: Page, base_url):
    """Matrix row On today: Today asks the API afresh and shows today's list anew; the address and `history.length`
    stay as they were."""
    now = today(base_url)
    sign_in(page, base_url)
    open_day(page, base_url, now)
    a_list_is_shown(page)
    url = page.url
    entries = page.evaluate("history.length")
    with page.expect_request(is_today_read):
        today_link(page).click()
    page.wait_for_load_state("networkidle")
    a_list_is_shown(page)
    assert page.locator(".notice").count() == 0
    assert page.url == url
    assert page.locator("#date").input_value() == dotted(now)
    assert page.evaluate("history.length") == entries


def test_today_past_midnight_opens_the_new_today(page: Page, base_url):
    """Matrix row Past midnight: the page last heard that today was yesterday (as if left open past the Venue's
    midnight); Today still asks the API and lands on its real today, not the remembered one."""
    now = today(base_url)
    yesterday = now - dt.timedelta(days=1)
    sign_in(page, base_url)
    rewritten = []

    def stale_today(route):
        if rewritten:
            route.fallback()
            return
        response = route.fetch()
        body = response.json()
        body["today"] = yesterday.isoformat()
        rewritten.append(True)
        route.fulfill(response=response, json=body)

    page.route("**/api/admin/bookings*", stale_today)
    shown = now + dt.timedelta(days=2)
    open_day(page, base_url, shown)
    assert rewritten
    link = today_link(page)
    assert link.get_attribute("href") == f"{BOOKINGS}?date={yesterday.isoformat()}"
    entries = page.evaluate("history.length")
    with page.expect_request(is_today_read):
        link.click()
    wait_for_day(page, base_url, now)
    page.wait_for_load_state("networkidle")
    a_list_is_shown(page)
    assert page.evaluate("history.length") == entries
    assert page.evaluate("sessionStorage.getItem('admin:last-day')") == now.isoformat()
    assert today_link(page).get_attribute("href") == f"{BOOKINGS}?date={now.isoformat()}"


def test_today_from_the_bare_address_where_sign_in_lands(page: Page, base_url):
    """Sign-in lands on `/admin/bookings` without `?date`: Today reads the API's today and the address becomes
    `?date=<today>` in the same history entry."""
    now = today(base_url)
    sign_in(page, base_url)
    assert page.url == base_url + BOOKINGS
    today_link(page).wait_for()
    page.wait_for_load_state("networkidle")
    entries = page.evaluate("history.length")
    with page.expect_request(is_today_read):
        today_link(page).click()
    wait_for_day(page, base_url, now)
    page.wait_for_load_state("networkidle")
    a_list_is_shown(page)
    assert page.evaluate("history.length") == entries


def test_a_late_today_answer_after_a_day_change_is_not_shown(page: Page, base_url):
    """The `reads` guard: Today's read is held, Next day is taken and answers; Today's late answer then changes
    neither the address, the field nor the list."""
    now = today(base_url)
    shown = now + dt.timedelta(days=3)
    nxt = shown + dt.timedelta(days=1)
    sign_in(page, base_url)
    open_day(page, base_url, shown)
    held = []

    def hold_today(route):
        if is_today_read(route.request):
            held.append(route)
        else:
            route.fallback()

    page.route("**/api/admin/bookings*", hold_today)
    with page.expect_request(is_today_read):
        today_link(page).click()
    deadline = time.monotonic() + 5
    while not held and time.monotonic() < deadline:
        page.wait_for_timeout(20)
    assert held, "Today's read was not held"

    with page.expect_response(lambda r: urlsplit(r.url).query == f"date={nxt.isoformat()}"):
        page.get_by_role("link", name="Next day").click()
    wait_for_day(page, base_url, nxt)
    a_list_is_shown(page)
    groups = page.locator("section.session-group, .session-groups-none").count()

    with page.expect_response(lambda r: is_today_read(r.request)):
        held[0].continue_()
    page.unroute("**/api/admin/bookings*")
    page.wait_for_load_state("networkidle")
    assert page.url == f"{base_url}{BOOKINGS}?date={nxt.isoformat()}"
    assert page.locator("#date").input_value() == dotted(nxt)
    assert page.locator("section.session-group, .session-groups-none").count() == groups
    assert page.evaluate("sessionStorage.getItem('admin:last-day')") == nxt.isoformat()


def test_today_is_not_rendered_before_the_first_answer(page: Page, base_url):
    """Matrix rows First load and Load failed: no guessed date before the API has answered; after a failed read the
    link stays only if a today was known from an earlier answer."""
    now = today(base_url)
    sign_in(page, base_url)
    held = []
    page.route("**/api/admin/bookings*", lambda route: held.append(route))
    later = now + dt.timedelta(days=5)
    with page.expect_request(lambda r: urlsplit(r.url).path == "/api/admin/bookings"):
        page.goto(f"{base_url}{BOOKINGS}?date={later.isoformat()}")
    page.get_by_role("link", name="Next day").wait_for()
    # the read is out and held: no answer yet, so no Today
    assert date_links(page) == ["Previous day", "Next day"]
    deadline = time.monotonic() + 5
    while not held and time.monotonic() < deadline:  # the handler runs once Playwright dispatches the request
        page.wait_for_timeout(20)
    assert held, "the read was not held"
    for route in held:
        route.continue_()
    page.unroute("**/api/admin/bookings*")
    today_link(page).wait_for()
    assert date_links(page) == DATE_LINKS

    # a failed read after an answer: the Notice, and Today from the earlier answer
    page.route(
        "**/api/admin/bookings*",
        lambda route: route.fulfill(
            status=500, content_type="application/json", body='{"detail": {"error": "internal_error"}}'
        ),
    )
    page.get_by_role("link", name="Next day").click()
    page.locator(".notice").wait_for()
    assert today_link(page).get_attribute("href") == f"{BOOKINGS}?date={now.isoformat()}"
    # Today failing too: the Notice, the address unchanged and the link kept
    url = page.url
    with page.expect_response(lambda r: is_today_read(r.request)) as failed:
        today_link(page).click()
    assert failed.value.status == 500
    page.locator(".notice").wait_for()
    assert page.url == url
    assert date_links(page) == DATE_LINKS
    # a failed first read (the 500 route stays on purpose): no answer, so no Today
    page.goto(f"{base_url}{BOOKINGS}?date={later.isoformat()}")
    page.locator(".notice").wait_for()
    assert date_links(page) == ["Previous day", "Next day"]


def test_the_date_bar_with_today_fits_at_320_and_200_percent_zoom(page: Page, base_url, browser: Browser):
    """FR-51: the three links never push the page sideways; on a phone and at 200 % zoom they keep to the view."""
    sign_in(page, base_url)
    page.set_viewport_size({"width": 320, "height": 640})
    open_day(page, base_url, today(base_url) + dt.timedelta(days=1))
    today_link(page).wait_for()
    for name in DATE_LINKS:
        box = page.get_by_role("link", name=name, exact=True).bounding_box()
        assert box["x"] >= 0 and box["x"] + box["width"] <= 320, (name, box)
    a11y.no_horizontal_scroll(page)
    with a11y.zoomed(browser, 1280, 800) as zoomed:
        sign_in(zoomed, base_url)
        today_link(zoomed).wait_for()
        view = zoomed.viewport_size
        for name in DATE_LINKS:
            box = zoomed.get_by_role("link", name=name, exact=True).bounding_box()
            assert box["x"] >= 0 and box["x"] + box["width"] <= view["width"], (name, box, view)
        scroll, client = zoomed.evaluate(
            "() => [document.documentElement.scrollWidth, document.documentElement.clientWidth]"
        )
        assert scroll <= client, (scroll, client)
