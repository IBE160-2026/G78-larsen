"""Landing order on narrow screens (FR-51, EXPERIENCE.md Narrow layout, Lisa 2026-12-02 and 2026-12-03).

Below 1024 px, wherever the layout stacks (a phone, 200 % zoom on a laptop), Landing reads top to bottom: the Wordmark,
Book seats and Book private sauna, the hero, the Venue description, the rail facts (or the Notice when the venue is not
loaded), then Before you come and the rest. The tagline "Heat, steam and the open sea" is laptop only (Lisa,
2026-12-03): stacked it is `display: none`, and the hero takes its gap under the Booking choices. The facts are rendered
twice, once in the rail and once in main, and each width shows one copy; the other is `display: none`, so the facts are
shown once and read once. At 1024 px and up the rail is as before (Wordmark, facts, note, choices) and main is
unchanged.
"""

from __future__ import annotations

import re
import time

import httpx
import pytest
from playwright.sync_api import Browser, Page

from . import a11y, trust

PHONE = {"width": 320, "height": 640}
NOTICE = "The venue details could not be loaded, please try again."
FACT_LINES = [
    "NORMAL OPENING HOURS",
    "Every day 10:00–22:00",
    "SESSIONS",
    "1 h 30 min",
    "PRICE",
    "NOK 250 per seat",
    "Private sauna from NOK 1850",
    "Opening hours may change. Check booking for the day you want.",
]


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace(" ", " ")).strip()


def _lines(locator) -> list[str]:
    return [_norm(t) for t in locator.inner_text().splitlines() if t.strip()]


def open_landing(page: Page, url: str) -> None:
    page.goto(url)
    page.locator("h1").first.wait_for()
    page.wait_for_load_state("networkidle")


def visible(page: Page, selector: str):
    """The one visible element for `selector`; fails if there is none or more than one."""
    found = page.locator(selector).filter(visible=True)
    assert found.count() == 1, f"{selector}: {found.count()} visible"
    return found


def page_order(page: Page, facts: str = ".rail-facts") -> list[tuple[str, float, float]]:
    """(name, top, bottom) in page coordinates for each part of Landing, in the order the spec reads them."""
    parts = [
        ("wordmark", "h1"),
        ("book seats", ".booking-choice[href='/book-seats']"),
        ("book private sauna", ".booking-choice[href='/private-sauna']"),
        ("hero", ".landing .hero"),
        ("description", ".venue-description"),
        ("facts", facts),
        ("before you come", "#before-you-come"),
        ("the saunas", "section.saunas"),
        ("band", ".landing .band"),
        ("find us", "section.find-us"),
    ]
    if facts == ".rail-facts":
        parts.insert(parts.index(("facts", facts)) + 1, ("note", ".rail-fact-note"))
    out = []
    for name, selector in parts:
        top, bottom = visible(page, selector).evaluate(
            "el => { const r = el.getBoundingClientRect(); return [r.top + scrollY, r.bottom + scrollY]; }"
        )
        out.append((name, top, bottom))
    return out


def assert_narrow_order(page: Page, facts: str = ".rail-facts") -> None:
    parts = page_order(page, facts)
    for (a, _, a_bottom), (b, b_top, _) in zip(parts, parts[1:], strict=False):
        assert a_bottom <= b_top + 0.5, f"{a} (bottom {a_bottom}) is not above {b} (top {b_top})"
    # the facts are in main, the choices in the rail
    assert page.locator("main .landing-facts").filter(visible=True).count() == 1
    assert visible(page, facts).evaluate("el => !!el.closest('main')")
    assert page.locator(".rail .booking-choices").is_visible()


def assert_no_horizontal_scroll(page: Page) -> None:
    scroll, client = page.evaluate("() => [document.documentElement.scrollWidth, document.documentElement.clientWidth]")
    assert scroll <= client, f"horizontal scroll: content {scroll} px wide, view {client} px"


def assert_hidden_copy_is_display_none(page: Page) -> None:
    """Each copy of the facts or Notice that is not shown is `display: none` (out of the accessibility tree too)."""
    states = page.evaluate("""() => Array.from(document.querySelectorAll('.landing-facts, .rail-landing-facts'))
        .map(el => ({cls: el.className, display: getComputedStyle(el).display,
                     shown: el.getClientRects().length > 0}))""")
    assert len(states) == 2, states
    assert sum(s["shown"] for s in states) == 1, states
    for s in states:
        if not s["shown"]:
            assert s["display"] == "none", s


def test_phone_reads_wordmark_choices_hero_description_facts_then_before(page: Page, base_url):
    page.set_viewport_size(PHONE)
    open_landing(page, base_url + "/")
    assert_narrow_order(page)
    assert _lines(page.locator("main .landing-facts")) == FACT_LINES
    assert _lines(page.locator(".rail")) == ["Saunalöyly", "Book seats", "Book private sauna"]
    assert_no_horizontal_scroll(page)


@pytest.mark.parametrize("screen", [(1366, 768), (1920, 1080)], ids=["683x384", "960x540"])
def test_200_percent_zoom_has_the_phone_order_and_no_horizontal_scroll(browser: Browser, base_url, screen):
    with a11y.zoomed(browser, *screen) as page:
        open_landing(page, base_url + "/")
        assert page.viewport_size == {"width": screen[0] // 2, "height": screen[1] // 2}
        assert_narrow_order(page)
        assert_no_horizontal_scroll(page)


def test_first_view_at_320x640_holds_the_wordmark_and_both_choices(page: Page, base_url):
    page.set_viewport_size(PHONE)
    open_landing(page, base_url + "/")
    for selector in ("h1", ".booking-choice[href='/book-seats']", ".booking-choice[href='/private-sauna']"):
        box = page.locator(selector).bounding_box()
        assert box and box["y"] >= 0 and box["y"] + box["height"] <= PHONE["height"], (selector, box)
    # the choices sit directly under the Wordmark, at the rail's {spacing.5} gap
    wordmark = page.locator("h1").bounding_box()
    choices = page.locator(".rail .booking-choices").bounding_box()
    assert 0 < choices["y"] - (wordmark["y"] + wordmark["height"]) <= 24 + 0.5, (wordmark, choices)


@pytest.mark.parametrize("width", [320, 599, 683, 800, 1023, 1024, 1366])
def test_tagline_is_laptop_only_and_the_hero_keeps_its_gap(page: Page, base_url, width):
    page.set_viewport_size({"width": width, "height": 800})
    open_landing(page, base_url + "/")
    tagline = page.locator(".hero-tagline")
    if width >= 1024:
        assert tagline.is_visible()
        assert _norm(tagline.inner_text()) == "Heat, steam and the open sea"
        return
    assert tagline.evaluate("el => getComputedStyle(el).display") == "none"  # not shown, not read
    assert "Heat, steam and the open sea" not in page.locator("body").aria_snapshot()
    # the hero sits {spacing.6} under the Booking choices, the gap the tagline had above it
    choices = page.locator(".rail .booking-choices").bounding_box()
    hero = page.locator(".landing .hero").bounding_box()
    assert abs(hero["y"] - (choices["y"] + choices["height"]) - 32) <= 0.5, (choices, hero)


@pytest.mark.parametrize("width", [320, 599, 683, 1023, 1024, 1366, 1920])
def test_facts_are_shown_once_and_read_once(page: Page, base_url, width):
    page.set_viewport_size({"width": width, "height": 800})
    open_landing(page, base_url + "/")
    assert page.locator(".rail-facts").count() == 2  # rendered twice ...
    visible(page, ".rail-facts")  # ... shown once
    visible(page, ".rail-fact-note")
    assert_hidden_copy_is_display_none(page)
    tree = page.locator("body").aria_snapshot()
    for text in ("Normal opening hours", "1 h 30 min", "NOK 250 per seat", "Opening hours may change"):
        assert tree.count(text) == 1, (text, tree)
    # the facts hold no link or focusable element, so tab order does not change
    focusable = "a, button, input, select, textarea, [tabindex]"
    for wrapper in (".landing-facts", ".rail-landing-facts"):
        assert page.locator(wrapper).locator(focusable).count() == 0, wrapper
    in_rail = visible(page, ".rail-facts").evaluate("el => !!el.closest('.rail')")
    assert in_rail == (width >= 1024)


@pytest.mark.parametrize("size", [(1366, 768), (1920, 1080)], ids=["1366x768", "1920x1080"])
def test_laptop_keeps_the_rail_and_main_as_before(page: Page, base_url, size):
    page.set_viewport_size({"width": size[0], "height": size[1]})
    open_landing(page, base_url + "/")
    assert _lines(page.locator(".rail")) == ["Saunalöyly", *FACT_LINES, "Book seats", "Book private sauna"]
    assert page.locator(".landing-facts").evaluate("el => getComputedStyle(el).display") == "none"
    shown = page.evaluate("""() => Array.from(document.querySelectorAll('main > *'))
        .filter(el => el.getClientRects().length > 0)
        .map(el => el.tagName === 'IMG' ? 'img:' + new URL(el.src).pathname
          : (el.querySelector('h2') ? el.querySelector('h2').textContent.trim() : el.className))""")
    assert shown == [
        "hero-tagline",
        "img:/images/hero-sauna-by-the-water.jpg",
        "venue-description",
        "Before you come",
        "The saunas",
        "img:/images/band-loyly-steam.jpg",
        "Find us",
    ]
    # the rail is left of main, and its Wordmark, facts, note and choices are in the first view
    rail, main = page.locator(".rail").bounding_box(), page.locator("main").bounding_box()
    assert rail["x"] + rail["width"] <= main["x"] + 0.5
    for selector in ("h1", ".rail .rail-facts", ".rail .rail-fact-note", ".booking-choice[href='/private-sauna']"):
        box = page.locator(selector).bounding_box()
        assert box and box["y"] >= 0 and box["y"] + box["height"] <= size[1], (selector, box)
    ys = [page.locator(s).bounding_box()["y"] for s in ("h1", ".rail .rail-facts", ".rail .rail-fact-note")]
    ys.append(page.locator(".rail .booking-choices").bounding_box()["y"])
    assert ys == sorted(ys)
    assert_rail_gap(page, ".rail .rail-fact-note")


def assert_rail_gap(page: Page, above: str) -> None:
    """On laptop the Booking choices sit {spacing.5} (24 px) under the facts' note or the Notice."""
    top = page.locator(above).bounding_box()
    choices = page.locator(".rail .booking-choices").bounding_box()
    assert abs(choices["y"] - (top["y"] + top["height"]) - 24) <= 0.5, (top, choices)


@pytest.mark.parametrize("width", [320, 800])
def test_main_facts_sit_in_the_landing_text_gutter(page: Page, base_url, width):
    page.set_viewport_size({"width": width, "height": 800})
    open_landing(page, base_url + "/")
    facts = page.locator(".landing-facts .rail-facts").bounding_box()
    text_left = page.locator(".venue-description").evaluate(
        "el => el.getBoundingClientRect().left + parseFloat(getComputedStyle(el).paddingLeft)"
    )
    assert abs(facts["x"] - text_left) <= 1, (facts, text_left)


def test_before_you_come_link_shows_and_focuses_the_section_with_the_facts_above(page: Page, base_url):
    page.set_viewport_size(PHONE)
    page.goto(base_url + "/#before-you-come")
    page.wait_for_function("() => document.activeElement && document.activeElement.id === 'before-you-come'")
    # a11y.assert_focus_visible wants the element's centre in view; at 320 px the section is taller than the window,
    # so this checks that its top (the heading) is in view instead
    section = page.locator("#before-you-come").bounding_box()
    heading = page.locator("#before-you-come-heading").bounding_box()
    assert section["y"] < PHONE["height"] and section["y"] + section["height"] > 0
    assert heading["y"] >= 0 and heading["y"] + heading["height"] <= PHONE["height"], heading
    facts = visible(page, ".rail-fact-note").bounding_box()
    assert facts["y"] + facts["height"] <= section["y"], (facts, section)
    assert visible(page, ".rail-facts").evaluate("el => !!el.closest('main')")


def test_axe_passes_at_320x640(page: Page, base_url):
    page.set_viewport_size(PHONE)
    open_landing(page, base_url + "/")
    a11y.check_axe(page)
    assert_no_horizontal_scroll(page)


def test_with_the_backend_stopped_the_notice_stands_where_the_facts_would_be(stack, page: Page, base_url):
    stack.compose("stop", "backend")
    try:
        page.set_viewport_size(PHONE)
        open_landing(page, base_url + "/")
        assert page.locator(".rail-facts").count() == 0
        notice = visible(page, ".notice")
        assert notice.evaluate("el => !!el.closest('main .landing-facts')")
        assert _norm(notice.inner_text()) == NOTICE
        assert_hidden_copy_is_display_none(page)
        assert page.locator("body").aria_snapshot().count(NOTICE) == 1
        assert_narrow_order(page, facts=".notice")
        assert _lines(page.locator(".rail")) == ["Saunalöyly", "Book seats", "Book private sauna"]
        assert_no_horizontal_scroll(page)
        a11y.check_axe(page)
        page.get_by_role("link", name="Book seats", exact=True).click()
        page.wait_for_url(base_url + "/book-seats")
        assert page.locator("h1").inner_text() == "Book seats"
        # laptop: the Notice is in the rail, with the choices {spacing.5} under it
        page.set_viewport_size({"width": 1366, "height": 768})
        open_landing(page, base_url + "/")
        assert visible(page, ".notice").evaluate("el => !!el.closest('.rail')")
        assert_rail_gap(page, ".rail .notice")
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
