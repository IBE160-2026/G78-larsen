"""The Fixed action bar on phones (FR-51, EXPERIENCE.md Narrow layout, DESIGN.md Fixed action bar).

Below 600 px, in a window at least 500 px tall, the Total block and "Continue booking" on Book seats, and Continue on
Private sauna, are drawn in a bar fixed to the bottom of the window. Their place in the DOM (in `.rail-book`, last in
tab order) does not change. The page reserves room under its content and sets `scroll-padding-bottom`, so no focused
element and no content stays under the bar (WCAG 2.4.11). In shorter windows (320 x 480, 400 % zoom, a landscape
phone) and from 600 px up there is no fixed bar. The Wordmark is centred in the column wherever the layout stacks (below
1024 px; Lisa, 2026-12-13) and compact below 600 px on every guest page: a 72 px logo centred over the 52 px name (Lisa,
2026-12-02).

Every key goes through `a11y.press` or `a11y.tab_to`; after each one this module also checks that no part of the
focused element is under the bar.
"""

from __future__ import annotations

import json
import re
import time

import httpx
import pytest
from playwright.sync_api import Page

from . import a11y, trust
from .guest import free_windows, open_session, sessions_read

PHONE = {"width": 320, "height": 640}
CONTINUE = "Continue booking"


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace(" ", " ")).strip()


def dotted(iso: str) -> str:
    y, m, d = iso.split("-")
    return f"{d}.{m}.{y}"


@pytest.fixture(scope="module")
def window(base_url) -> dict:
    """A Window on a date with no Booking at all, so every Session and every Sauna is free."""
    return free_windows(base_url)[0]


def open_at(page: Page, base_url: str, path: str, size: dict = PHONE) -> None:
    page.set_viewport_size(size)
    page.goto(base_url + path)
    page.wait_for_selector(".cal-grid")
    page.wait_for_load_state("networkidle")


_BAR = """() => {
  const bar = document.querySelector('.action-bar');
  if (!bar) return null;
  const s = getComputedStyle(bar), r = bar.getBoundingClientRect();
  return {position: s.position, top: r.top, bottom: r.bottom, left: r.left, width: r.width, height: r.height,
          background: s.backgroundColor, borderTop: s.borderTopWidth + ' ' + s.borderTopStyle + ' ' + s.borderTopColor,
          padding: s.padding, boxShadow: s.boxShadow,
          vw: document.documentElement.clientWidth, vh: document.documentElement.clientHeight};
}"""


def bar(page: Page) -> dict:
    state = page.evaluate(_BAR)
    assert state is not None, "the page has no .action-bar"
    return state


def assert_fixed_bar(page: Page) -> dict:
    """The bar is fixed at the bottom of the window, full width, in DESIGN.md's look."""
    b = bar(page)
    assert b["position"] == "fixed", b
    assert abs(b["bottom"] - b["vh"]) <= 1, b
    assert b["left"] == 0 and abs(b["width"] - b["vw"]) <= 1, b
    assert b["background"] == "rgb(253, 252, 247)", b  # --color-surface #FDFCF7
    assert b["borderTop"] == "1px solid rgb(111, 134, 147)", b  # --color-border #6F8693
    assert b["padding"] == "12px", b  # --space-3
    assert b["boxShadow"] == "none", b
    button = page.locator(".action-bar .button-primary").bounding_box()
    assert abs(button["width"] - (b["width"] - 24)) <= 1, (button, b)  # a full-width Primary button
    assert button["height"] >= 24
    return b


def assert_no_fixed_bar(page: Page) -> None:
    assert bar(page)["position"] != "fixed", bar(page)


_UNDER_BAR = """() => {
  const el = document.activeElement, bar = document.querySelector('.action-bar');
  if (!el || !bar || bar.contains(el)) return null;
  const r = el.getBoundingClientRect(), b = bar.getBoundingClientRect(), s = getComputedStyle(el);
  // the focus ring is part of what must stay visible: outline width plus offset below the border box
  const ring = s.outlineStyle === 'none' ? 0 : Math.max(0, parseFloat(s.outlineWidth) + parseFloat(s.outlineOffset));
  const bottom = r.bottom + ring;
  return bottom > b.top + 0.5 ? (el.tagName + ' ' + (el.getAttribute('aria-label') || el.textContent || '')
    .trim().slice(0, 60) + ' bottom ' + bottom + ' > bar top ' + b.top) : null;
}"""


def assert_focus_clear_of_bar(page: Page) -> None:
    covered = page.evaluate(_UNDER_BAR)
    assert covered is None, f"the focused element is under the bar: {covered}"


def tab_walk(page: Page, key: str, until, max_steps: int = 80) -> list[str]:
    """Press `key` until `until` has focus. After each press, first no part of the focused element (its focus ring
    included) is under the bar where the browser's own focus scroll put it, then `a11y.assert_focus_visible` (which
    scrolls the element into view itself) checks the ring. Returns the focus stops' text."""
    stops = []
    for _ in range(max_steps):
        page.keyboard.press(key)
        assert_focus_clear_of_bar(page)
        a11y.assert_focus_visible(page)
        stops.append(_norm(page.evaluate("() => document.activeElement.textContent || ''")))
        if until.evaluate("el => el === document.activeElement"):
            return stops
    raise AssertionError(f"{until} was not reached in {max_steps} presses of {key}")


def assert_end_clear_of_bar(page: Page) -> None:
    """Scrolled to the bottom, the last link (Privacy notice) and everything else of the page sit above the bar: the
    room the page reserves is at least the bar's rendered height."""
    page.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
    page.wait_for_timeout(100)
    b = assert_fixed_bar(page)
    privacy = page.locator(".rail").get_by_role("link", name="Privacy notice", exact=True).bounding_box()
    assert privacy["y"] + privacy["height"] <= b["top"], (privacy, b)
    lowest = page.evaluate(
        """() => Math.max(...[...document.querySelectorAll('.shell *')]
             .filter(e => !e.closest('.action-bar') && e.children.length === 0)  // content, not padded boxes
             .map(e => e.getBoundingClientRect())
             .filter(r => r.width > 0 && r.height > 0)
             .map(r => r.bottom))"""
    )
    assert lowest <= b["top"], (lowest, b)


def choose_seats_and_session(page: Page, iso: str) -> None:
    a11y.tab_to(page, page.locator("#date"))
    page.keyboard.type(dotted(iso))
    with sessions_read(page):
        a11y.press(page, "Enter")
    # the Sessions are read again for 2 Seats; the row is chosen once they are drawn again
    with sessions_read(page, 2):
        page.locator("label.cell:has(#seats-2)").click()
    session = page.locator(".session-row input:not([disabled])").first
    page.locator(".session-row:has(input:not([disabled]))").first.click()
    assert session.is_checked()


# ------------------------------------------------------------------ Book seats


def test_book_seats_bar_holds_the_empty_total_and_continue_once(page: Page, base_url):
    open_at(page, base_url, "/book-seats")
    assert_fixed_bar(page)
    action = page.locator(".action-bar")
    assert action.locator(".total").count() == 1
    assert _norm(action.locator(".total").inner_text()) == ""  # nothing chosen: the Total line is empty
    assert action.locator(".total").get_attribute("aria-live") == "polite"
    assert page.get_by_role("button", name=CONTINUE).count() == 1  # Continue exists once
    assert action.get_by_role("button", name=CONTINUE).count() == 1
    # the bar keeps its DOM place: in the rail, first in .rail-book
    assert page.evaluate("() => document.querySelector('.rail-book').firstElementChild.className") == "action-bar"


def test_book_seats_total_updates_in_the_bar_and_the_bar_stays_while_scrolling(page: Page, base_url, window):
    open_at(page, base_url, "/book-seats")
    empty = bar(page)["height"]
    choose_seats_and_session(page, window["date"])
    assert bar(page)["height"] == empty  # the empty Total line keeps its height: the bar does not grow
    assert _norm(page.locator(".action-bar .total").inner_text()) == "Total NOK 500 incl. VAT"
    height = page.evaluate("document.documentElement.scrollHeight")
    for y in (0, height // 2, height):
        page.evaluate(f"window.scrollTo(0, {y})")
        page.wait_for_timeout(50)
        assert_fixed_bar(page)
        total = page.locator(".action-bar .total").bounding_box()
        assert 0 <= total["y"] and total["y"] + total["height"] <= PHONE["height"], (y, total)
    assert_end_clear_of_bar(page)


def test_book_seats_end_of_page_is_above_the_bar_with_nothing_chosen(page: Page, base_url):
    open_at(page, base_url, "/book-seats")
    assert_end_clear_of_bar(page)


def test_book_seats_keyboard_walk_never_puts_focus_under_the_bar(page: Page, base_url, window):
    open_at(page, base_url, "/book-seats")
    choose_seats_and_session(page, window["date"])
    page.evaluate("window.scrollTo(0, 0)")
    page.locator("h1").focus()
    rail = page.locator(".rail")
    stops = tab_walk(page, "Tab", rail.get_by_role("link", name="Privacy notice", exact=True))
    # Continue is still the last stop before the rail facts
    i = stops.index(CONTINUE)
    assert stops[i + 1] == "Book a private sauna", stops
    tab_walk(page, "Shift+Tab", page.locator("#date"))


def continue_with_errors(page: Page) -> None:
    """Press Continue in the bar: the Error summary at the top takes focus, as today."""
    page.get_by_role("button", name=CONTINUE).click()
    page.wait_for_function("() => document.activeElement && document.activeElement.classList.contains('error-summary')")
    # a click, so no focus ring is drawn; the summary is at the top, in view, and not under the bar
    box = page.locator(".error-summary").bounding_box()
    assert box["y"] >= 0, box
    assert_focus_clear_of_bar(page)


def follow_each_error_link(page: Page) -> None:
    """Follow each Error summary link with the keyboard (Tab to it, Enter). The link moves focus with `focus()` to
    its field; that field is never under the bar."""
    continue_with_errors(page)
    links = page.locator(".error-summary a").count()
    assert links > 0
    for i in range(links):
        if i:
            continue_with_errors(page)
        for _ in range(i + 1):
            page.keyboard.press("Tab")
        assert page.evaluate("() => document.activeElement.closest('.error-summary') !== null")
        page.keyboard.press("Enter")
        page.wait_for_function("() => !document.activeElement.closest('.error-summary')")
        assert_focus_clear_of_bar(page)
        a11y.assert_focus_visible(page)


def test_book_seats_continue_with_errors_focuses_the_error_summary(page: Page, base_url):
    open_at(page, base_url, "/book-seats")
    follow_each_error_link(page)  # "Choose a date"


def test_book_seats_error_summary_links_focus_fields_clear_of_the_bar(page: Page, base_url, window):
    open_at(page, base_url, "/book-seats")
    a11y.tab_to(page, page.locator("#date"))
    page.keyboard.type(dotted(window["date"]))
    # wait for the read, not for `.session-rows`: the list is drawn empty once first, and a link followed then
    # finds no Session radio and focuses the whole fieldset, which grows under the bar when the rows arrive (F8)
    with sessions_read(page):
        a11y.press(page, "Enter")
    follow_each_error_link(page)  # "Choose the number of seats", "Choose a session"


def test_book_seats_venue_unavailable_notice_in_the_bar(stack, page: Page, base_url):
    """Without the backend the Notice stands in for the Total, in the bar: the room kept for it is enough."""
    stack.compose("stop", "backend")
    try:
        page.set_viewport_size(PHONE)
        page.goto(base_url + "/book-seats")
        page.locator(".action-bar .notice").wait_for()
        assert_fixed_bar(page)
        assert_end_clear_of_bar(page)
        page.evaluate("window.scrollTo(0, 0)")
        page.locator("h1").focus()
        tab_walk(page, "Tab", page.locator(".rail").get_by_role("link", name="Privacy notice", exact=True))
    finally:
        stack.compose("start", "backend")
        stack.wait()
        # the next test needs the API through the proxy again, not only a healthy container
        deadline = time.monotonic() + 60
        while True:
            try:
                if httpx.get(base_url + "/api/windows", timeout=10, verify=trust.context()).status_code == 200:
                    break
            except httpx.HTTPError:
                pass
            assert time.monotonic() < deadline, "the API did not come back after the backend restart"
            time.sleep(0.5)


def test_book_seats_axe_and_no_horizontal_scroll_at_320(page: Page, base_url, window):
    open_at(page, base_url, "/book-seats")
    choose_seats_and_session(page, window["date"])
    a11y.check_axe(page)
    a11y.no_horizontal_scroll(page)


# ------------------------------------------------------------------ Private sauna


def test_private_sauna_bar_holds_continue_only(page: Page, base_url):
    open_at(page, base_url, "/private-sauna")
    assert_fixed_bar(page)
    action = page.locator(".action-bar")
    assert action.locator(".total, .total-block").count() == 0  # no Total on Private sauna
    assert [_norm(t) for t in action.locator("button, a").all_inner_texts()] == [CONTINUE]
    assert page.get_by_role("button", name=CONTINUE).count() == 1


def test_private_sauna_keyboard_walk_and_end_of_page(page: Page, base_url, window):
    open_at(page, base_url, "/private-sauna")
    a11y.tab_to(page, page.locator("#date"))
    page.keyboard.type(dotted(window["date"]))
    a11y.press(page, "Enter")
    page.wait_for_selector("#saunas, .private-empty")
    page.evaluate("window.scrollTo(0, 0)")
    page.locator("h1").focus()
    rail = page.locator(".rail")
    stops = tab_walk(page, "Tab", rail.get_by_role("link", name="Privacy notice", exact=True))
    assert stops[stops.index(CONTINUE) + 1] == "Book seats", stops
    tab_walk(page, "Shift+Tab", page.locator("#date"))
    assert_end_clear_of_bar(page)


def test_private_sauna_continue_with_errors_and_the_error_summary_links(page: Page, base_url, window):
    open_at(page, base_url, "/private-sauna")
    follow_each_error_link(page)  # "Choose a date"
    page.locator("#date").focus()  # the link above already put focus there
    page.keyboard.type(dotted(window["date"]))
    a11y.press(page, "Enter")
    page.wait_for_selector("#saunas")
    follow_each_error_link(page)  # "Choose a sauna and a session"


def test_private_sauna_axe_and_no_horizontal_scroll_at_320(page: Page, base_url):
    open_at(page, base_url, "/private-sauna")
    a11y.check_axe(page)
    a11y.no_horizontal_scroll(page)


# ------------------------------------------------------------------ no bar: short windows and 600 px and up


@pytest.mark.parametrize(
    "size",
    [
        {"width": 320, "height": 480},
        {"width": 320, "height": 256},  # 400 % zoom on 1280 x 1024
        {"width": 568, "height": 320},  # a landscape phone
        {"width": 683, "height": 384},  # 200 % zoom on 1366 x 768
        {"width": 960, "height": 540},  # 200 % zoom on 1920 x 1080
    ],
    ids=["320x480", "320x256-400pct", "568x320-landscape", "683x384-200pct", "960x540-200pct"],
)
@pytest.mark.parametrize("path", ["/book-seats", "/private-sauna"])
def test_no_fixed_bar_in_short_or_wide_windows(page: Page, base_url, size, path):
    open_at(page, base_url, path, size)
    assert_no_fixed_bar(page)
    assert page.evaluate("getComputedStyle(document.documentElement).scrollPaddingBottom") in ("auto", "0px")
    # the action is in the flow, in the rail after the Session list, as before
    continue_box = page.get_by_role("button", name=CONTINUE).bounding_box()
    main = page.locator("#main").bounding_box()
    assert continue_box["y"] >= main["y"] + main["height"] - 1, (continue_box, main)


# ------------------------------------------------------------------ the compact Wordmark


_WORDMARK = """() => {
  const logo = document.querySelector('.rail .wordmark-logo').getBoundingClientRect();
  const name = document.querySelector('.rail .wordmark-name');
  const n = name.getBoundingClientRect();
  const rail = document.querySelector('.rail-inner');
  const r = rail.getBoundingClientRect();
  return {logoW: logo.width, logoH: logo.height, logoCx: logo.left + logo.width / 2, nameCx: n.left + n.width / 2,
          gap: n.top - logo.bottom, logoTop: logo.top, nameLeft: n.left, columnCx: r.left + r.width / 2,
          columnLeft: r.left + parseFloat(getComputedStyle(rail).paddingLeft),
          fontSize: getComputedStyle(name).fontSize};
}"""


def wordmark(page: Page) -> dict:
    page.evaluate("window.scrollTo(0, 0)")
    return page.evaluate(_WORDMARK)


def assert_compact_wordmark(page: Page) -> None:
    w = wordmark(page)
    assert w["logoW"] == 72 and w["logoH"] == 72, w
    assert abs(w["logoCx"] - w["nameCx"]) <= 1, w  # the logo centred over the name
    assert abs(w["nameCx"] - w["columnCx"]) <= 1, w  # and both centred in the column
    assert abs(w["gap"] - 12) <= 1, w  # --space-3
    assert w["fontSize"] == "52px", w  # type tokens do not change on narrow screens


def test_compact_wordmark_on_book_seats_stays_in_the_rail_below_the_session_list(page: Page, base_url, window):
    open_at(page, base_url, "/book-seats")
    choose_seats_and_session(page, window["date"])
    assert_compact_wordmark(page)
    sessions = page.locator("#sessions").bounding_box()
    logo = page.locator(".rail .wordmark-logo").bounding_box()
    assert logo["y"] >= sessions["y"] + sessions["height"], (logo, sessions)


def test_compact_wordmark_on_review(page: Page, base_url, window):
    page.set_viewport_size(PHONE)
    open_session(page, base_url)
    page.evaluate(
        "d => sessionStorage.setItem('draft:seats', d)",
        json.dumps(
            {
                "date": window["date"],
                "seats": 2,
                "window_id": window["id"],
                "name": "Bar Guest",
                "email": "bar@example.com",
            }
        ),
    )
    page.goto(base_url + "/book-seats/review")
    page.get_by_role("button", name="Pay NOK 500").wait_for()
    assert_compact_wordmark(page)
    assert page.locator(".action-bar").count() == 0  # no bar on Review


def test_wordmark_is_full_size_from_600_and_centred_until_the_rail_is_beside_main(page: Page, base_url):
    # "/" has the h1 Wordmark, /book-seats the one in the flex rail, /terms the plain link in the rail
    for path in ("/", "/book-seats", "/terms"):
        for width in (599, 600, 683, 1023, 1024):
            page.set_viewport_size({"width": width, "height": 700})
            page.goto(base_url + path)
            page.wait_for_load_state("networkidle")
            if width < 600:
                assert_compact_wordmark(page)
                continue
            w = wordmark(page)
            at = (path, width, w)
            assert w["fontSize"] == "52px", at
            assert w["logoW"] == 117 and w["logoH"] == 117, at
            assert abs(w["gap"] - 18) <= 1, at  # --space-4
            assert abs(w["logoCx"] - w["nameCx"]) <= 1, at  # the logo centred over the name
            if width < 1024:
                assert abs(w["nameCx"] - w["columnCx"]) <= 1, at  # stacked: centred in the column
            else:
                assert abs(w["nameLeft"] - w["columnLeft"]) <= 1, at  # laptop: in line with the rail text
