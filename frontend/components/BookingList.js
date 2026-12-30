'use client';

// The Booking list of one day (FR-16, UX-DR31, UX-DR37): a date Text field with "Previous day", "Next day" and
// "Today", then one Session group per session in time order.
//
// - The day lives in the address (`/admin/bookings?date=yyyy-mm-dd`), so a reload keeps it. Without `?date`
//   the API answers for its own `today`; the browser clock is never read (AD-4, AD-16).
// - "Previous day" and "Next day" are real Text links to the neighbouring dates. The date field commits on Enter or
//   blur; a malformed date shows the Field error "Enter the date as dd.mm.yyyy". Every day change (link, typed date,
//   calendar pick, Today) replaces the history entry: the Administrator session keeps one entry (AD-27), so Back
//   never moves between days and leaves no stored screenshot of a day with guest data behind.
// - "Today" comes last, after Previous day and Next day (spec-booking-list-today-link, Lisa 2026-12-04): those move
//   relative to the day shown, Today does not. It is rendered once an answer has given the API's `today` (never a
//   guessed date), on today too, and stays after a failed read. Its `href` is that last known today, but a plain
//   activation (click or Enter) always asks the API afresh without `?date` and shows that answer, so a page left
//   open past the Venue's midnight opens the new today and Today on today reloads it. The address is replaced only
//   if the answer's day differs from it, and that day is then not read a second time. A modifier click keeps the
//   browser's own behaviour.
// - "Choose from calendar" beside the field opens a pop-up month calendar (DayPickerPopup) where every day, past and
//   future, can be picked; a pick clears any Field error and replaces the address exactly as a typed date does.
// - Each group: the time in session-time-selected (named "Session 10:00 to 11:30") and the figures on one line in
//   tabular figures, with "No bookings" on that same line when the session is empty; otherwise the Booking table. A session with no Seats left has the unavailable header with
//   "Seats left 0" and "Sold out" in weight 600, so the state is said in words.
// - Each Booking shows its status (Active or Cancelled; a cancelled one takes no Seats) and, under its row, one line
//   per entry of its Change history: "Moved 1 seat on 24.11.2026 14:05 from 01.12.2026 10:00–11:30 to
//   01.12.2026 11:30–13:00 · new booking ABCD1234" (Story 4.2, Lisa 2026-11-24), or "Gave up 1 seat on 24.11.2026
//   14:05 for a voucher of NOK 250" (never the code). A cancelled Booking's Status is "Cancelled 24.11.2026 14:05 ·
//   Guest · Voucher" (Story 4.3, Lisa 2026-11-24). A cancelled Private sauna's line is "Cancelled on 24.11.2026 14:05
//   for a refund" or "… for a voucher of NOK 3150", a moved one's "Moved on 24.11.2026 14:05 from Kajo 01.12.2026
//   10:00–11:30 to Kajo 01.12.2026 11:30–13:00" (Story 5.3, Lisa 2026-11-26).
// - Story 5.4 (FR-31, AD-25): after the figures line and before the Booking table, every group (also one with no
//   Bookings) has the "Saunas" table: one row per Sauna in Fill order with its Seats counted ("7 of 7", "0 of 12"),
//   "Booked whole · {ref}", "Blocked" or "Private sauna only", always in words, never by colour alone. The rows are
//   the API's `placement` as given; the page computes no Placement.
// - Phone check (spec-admin-phone-goal-b, Lisa 2026-12-03): Status comes right after Reference. Cancelled Bookings
//   are hidden until "Show cancelled ({n})" under the day links is ticked (n = the day's cancelled
//   Bookings); the choice is kept per tab (`lib/admin-view`) and changes no address (AD-27) and no figure. Shown, they
//   come last in their group, in a muted row class, with "Cancelled" in italics: said in words, never struck through.
//   A group whose Bookings are all cancelled says "No active bookings" while they are hidden. An email never breaks
//   inside its name or domain, only before "@": the column grows and the table scrolls in its own box. A Private
//   sauna's name in Seats is right-aligned like the numbers.
// - The day shown is kept per tab (`lib/admin-view`), so the Administrator bar's Booking list link returns to it
//   (spec-b2-booking-list-remembers-day); it is the API's answer, so the browser clock is still never read.
// - Stored text (name, email) is rendered as React text, never as HTML (IV-5).
// - A 401 loads Sign-in as a new document; any other failure shows the "please try again" Notice.
import { useRouter, useSearchParams } from 'next/navigation';
import { Fragment, useCallback, useEffect, useRef, useState } from 'react';
import { leaveForSignIn } from './AdminBar';
import DayPickerPopup from './DayPickerPopup';
import FieldError from './FieldError';
import Notice from './Notice';
import TextLink from './TextLink';
import { readShowCancelled, writeLastDay, writeShowCancelled } from '@/lib/admin-view';
import { ApiError, api } from '@/lib/api';
import { BOOK, BOOKING_LIST } from '@/lib/copy';
import { addDays, clockTime, dotted, dottedTime, parseDotted } from '@/lib/dates';
import { nok } from '@/lib/venue-format';

export const BOOKINGS_PATH = '/admin/bookings';
const ISO = /^\d{4}-\d{2}-\d{2}$/;
const C = BOOKING_LIST.columns;

const dayHref = (iso) => `${BOOKINGS_PATH}?date=${iso}`;
const COLUMNS = 7;

/** "01.12.2026 10:00–11:30" of a Window `{start, end}` in Venue time. */
const sessionText = (w) => `${dottedTime(w.start)}–${clockTime(w.end)}`;

/** One history line of a Booking: a move (Story 4.2), a Voucher Change (Story 4.3), a Private sauna's cancel
 * (Story 5.3: for a refund, or for a voucher of its value) or a Private sauna's move (Story 5.3: both Saunas). */
function historyLine(entry) {
  if (entry.action === 'cancel') {
    return BOOKING_LIST.cancelledFor(dottedTime(entry.at),
      entry.voucher_value_ore == null ? null : nok(entry.voucher_value_ore));
  }
  if (entry.action === 'voucher') {
    return BOOKING_LIST.gaveUp(entry.seats, dottedTime(entry.at), nok(entry.voucher_value_ore));
  }
  if (entry.action === 'move' && entry.from_sauna && entry.to_sauna) {
    return BOOKING_LIST.movedWhole(dottedTime(entry.at), entry.from_sauna.name, sessionText(entry.from_window),
      entry.to_sauna.name, sessionText(entry.to_window));
  }
  const line = BOOKING_LIST.moved(entry.seats, dottedTime(entry.at), sessionText(entry.from_window),
    sessionText(entry.to_window));
  return entry.new_reference ? line + BOOKING_LIST.newBooking(entry.new_reference) : line;
}

const isCancelled = (b) => b.status === 'cancelled';

/** The Status cell: "Active", or "Cancelled 24.11.2026 14:05 · Guest · Voucher" (Story 4.3) with the word
 * "Cancelled" in italics (spec-admin-phone-goal-b). */
function statusText(b) {
  if (!isCancelled(b)) return BOOKING_LIST.status[b.status] ?? b.status;
  const word = BOOKING_LIST.status.cancelled;
  const full = b.cancelled_at
    ? BOOKING_LIST.cancelledAt(dottedTime(b.cancelled_at), BOOKING_LIST.cause[b.cancel_cause],
      BOOKING_LIST.remedy[b.cancel_remedy])
    : word;
  return (
    <>
      <em>{word}</em>
      {full.slice(word.length)}
    </>
  );
}

/** An email that may break only before its "@": the name and the "@domain" are each kept whole (`.email-part`),
 * so the column grows to the longer part instead of splitting it. Other text stays as it is. */
function emailText(text) {
  if (typeof text !== 'string') return text;
  const at = text.indexOf('@');
  if (at < 1 || /\s/.test(text)) return text;
  return (
    <>
      <span className="email-part">{text.slice(0, at)}</span>
      <wbr />
      <span className="email-part">{text.slice(at)}</span>
    </>
  );
}

/** The "Seats counted" cell of one Placement row (Story 5.4). */
function countedText(p) {
  if (p.state === 'whole') return BOOKING_LIST.bookedWhole(p.reference);
  if (p.state === 'blocked') return BOOKING_LIST.blocked;
  if (p.state === 'marked') return BOOKING_LIST.privateOnly;
  return BOOKING_LIST.counted(p.seats, p.capacity);
}

/**
 * A table's own scroll box (FR-51, WCAG 1.4.10): on a narrow screen the table keeps its columns and scrolls inside
 * this box, so the page never scrolls sideways. A region named after the table, reachable by keyboard so it can be
 * scrolled without a pointer.
 */
function TableScroll({ label, children }) {
  return (
    <div className="table-scroll" tabIndex={0} role="region" aria-label={label}>
      {children}
    </div>
  );
}

/** The "Saunas" table of a Session group: the API's Placement rows in Fill order (FR-31, AD-25). */
function SaunaTable({ placement, start, end }) {
  return (
    <TableScroll label={BOOKING_LIST.saunasCaption(start, end)}>
      <table className="booking-table placement-table">
        <caption className="visually-hidden">{BOOKING_LIST.saunasCaption(start, end)}</caption>
        <colgroup>
          <col className="col-sauna" />
          <col />
        </colgroup>
        <thead>
          <tr>
            <th scope="col">{BOOKING_LIST.saunaColumns.sauna}</th>
            <th scope="col">{BOOKING_LIST.saunaColumns.counted}</th>
          </tr>
        </thead>
        <tbody>
          {placement.map((p) => (
            <tr key={p.sauna.id} className="placement-row">
              <th scope="row">{p.sauna.name}</th>
              <td className="tabular">{countedText(p)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </TableScroll>
  );
}

function SessionGroup({ session, showCancelled }) {
  const start = clockTime(session.start);
  const end = clockTime(session.end);
  const full = session.seats_left <= 0;
  // active first in the API's order (oldest first), then the cancelled ones, only when shown
  const active = session.bookings.filter((b) => !isCancelled(b));
  const cancelled = session.bookings.filter(isCancelled);
  const rows = showCancelled ? [...active, ...cancelled] : active;
  const none = session.bookings.length === 0 ? BOOKING_LIST.noBookings
    : rows.length === 0 ? BOOKING_LIST.noActiveBookings : null;
  return (
    <section className={full ? 'session-group session-group-full' : 'session-group'}>
      <div className="session-group-header">
        <h2 className="session-group-time tabular" aria-label={BOOKING_LIST.session(start, end)}>
          {start}–{end}
        </h2>
        <p className="session-group-figures tabular">
          <span>{BOOKING_LIST.seatCapacity(session.seat_capacity)}</span>
          <span aria-hidden="true"> · </span>
          <span>{BOOKING_LIST.seatsBooked(session.seats_booked)}</span>
          <span aria-hidden="true"> · </span>
          {full ? (
            <>
              <strong>{BOOKING_LIST.seatsLeft(session.seats_left)}</strong>
              <span aria-hidden="true"> · </span>
              <strong>{BOOKING_LIST.soldOut}</strong>
            </>
          ) : (
            <span>{BOOKING_LIST.seatsLeft(session.seats_left)}</span>
          )}
        </p>
        {none && <p className="session-group-none">{none}</p>}
      </div>
      {(session.placement || []).length > 0 && <SaunaTable placement={session.placement} start={start} end={end} />}
      {rows.length > 0 && (
        <TableScroll label={BOOKING_LIST.caption(start, end)}>
          <table className="booking-table">
            <caption className="visually-hidden">{BOOKING_LIST.caption(start, end)}</caption>
            <colgroup>
              <col className="col-reference" />
              <col className="col-status" />
              <col className="col-name" />
              <col />
              <col className="col-seats" />
              <col className="col-total" />
              <col className="col-time" />
            </colgroup>
            <thead>
              <tr>
                <th scope="col">{C.reference}</th>
                <th scope="col">{C.status}</th>
                <th scope="col">{C.name}</th>
                <th scope="col">{C.email}</th>
                <th scope="col" className="num">
                  {C.seats}
                </th>
                <th scope="col" className="num">
                  {C.total}
                </th>
                <th scope="col" className="num">
                  {C.time}
                </th>
              </tr>
            </thead>
            <tbody>
              {rows.map((b) => (
                <Fragment key={b.reference}>
                  <tr className={isCancelled(b) ? 'booking-row booking-cancelled' : 'booking-row'}>
                    <td className="tabular">{b.reference}</td>
                    <td>{statusText(b)}</td>
                    <td>{b.name}</td>
                    <td className="col-email">{emailText(b.email)}</td>
                    {/* a Whole-sauna booking names its Sauna in the Seats column (Story 5.2, FR-16), right-aligned
                        like the numbers */}
                    <td className="num">{b.kind === 'whole' ? b.sauna?.name : b.seats}</td>
                    <td className="num">{nok(b.total_ore)}</td>
                    <td className="num">{dottedTime(b.created_at)}</td>
                  </tr>
                  {(b.history || []).map((entry, i) => (
                    <tr className={isCancelled(b) ? 'booking-history booking-cancelled' : 'booking-history'} key={i}>
                      <td colSpan={COLUMNS} className="tabular">
                        {historyLine(entry)}
                      </td>
                    </tr>
                  ))}
                </Fragment>
              ))}
            </tbody>
          </table>
        </TableScroll>
      )}
    </section>
  );
}

export default function BookingList() {
  const router = useRouter();
  const params = useSearchParams();
  const raw = params.get('date');
  // a malformed address, or a date that does not exist (2026-02-30), shows the API's today
  const asked = raw && ISO.test(raw) && parseDotted(dotted(raw)) === raw ? raw : null;
  const [result, setResult] = useState({ status: 'loading', data: null });
  const [text, setText] = useState(asked ? dotted(asked) : '');
  const [error, setError] = useState(null);
  const [showCancelled, setShowCancelled] = useState(false);

  // the tab's choice, read after mounting (no storage while rendering on the server)
  useEffect(() => {
    setShowCancelled(readShowCancelled());
  }, []);

  const toggleCancelled = (e) => {
    setShowCancelled(e.target.checked);
    writeShowCancelled(e.target.checked);
  };

  // every read takes the next number; only the latest one's answer is shown (a day change or Today while another
  // read is under way, or leaving the page, makes the earlier one stale)
  const reads = useRef(0);
  // the day a Today answer has already shown, so the address it replaces is not read a second time
  const answered = useRef(null);

  // one read of the list: `?date=` the day, or without it for the API's today; `then` gets the answer once shown
  const read = useCallback((day, then) => {
    const mine = ++reads.current;
    // the previous day's sessions never stay on screen under the new address
    setResult({ status: 'loading', data: null });
    api(day ? `/api/admin/bookings?date=${day}` : '/api/admin/bookings')
      .then((data) => {
        if (mine !== reads.current) return;
        setResult({ status: 'ok', data });
        writeLastDay(data.date); // without `?date`, the API's today
        setText(dotted(data.date));
        setError(null);
        if (then) then(data);
      })
      .catch((err) => {
        if (mine !== reads.current) return;
        if (err instanceof ApiError && err.status === 401) {
          leaveForSignIn();
          return;
        }
        setResult({ status: 'failed', data: null });
      });
  }, []);

  useEffect(() => {
    const done = answered.current;
    answered.current = null;
    // leaving the page (or the next day change) makes any read still under way stale
    const stale = () => {
      reads.current += 1;
    };
    if (asked && asked === done) return stale; // Today's answer is already on screen
    if (asked) {
      setText(dotted(asked));
      setError(null);
      writeLastDay(asked); // at once, so the bar's link returns here even before the day has loaded
    }
    read(asked);
    return stale;
  }, [asked, read]);

  // Today: always the API's today afresh, also on today itself (spec-booking-list-today-link); a modifier or
  // non-primary click keeps the browser's own handling of the link
  const goToday = (e) => {
    if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    e.preventDefault();
    setError(null);
    read(null, (data) => {
      if (data.date !== asked) {
        answered.current = data.date;
        router.replace(dayHref(data.date));
      }
    });
  };

  const shown = asked || (result.data && result.data.date);
  // while the next day loads, the box keeps the last known count, so the date bar does not jump; only the first
  // load has none
  const lastCount = useRef(null);
  // likewise the API's today, for rendering the Today link and its `href`: kept while a day loads or after a failed
  // read, never guessed; activating the link reads today afresh
  const lastToday = useRef(null);
  if (result.data) {
    lastCount.current = result.data.windows.reduce((n, w) => n + w.bookings.filter(isCancelled).length, 0);
    lastToday.current = result.data.today;
  }
  const cancelledCount = lastCount.current;
  const today = lastToday.current;

  const commit = () => {
    const iso = parseDotted(text);
    if (!iso) {
      setError(BOOK.dateFormat);
      return;
    }
    setError(null);
    setText(dotted(iso));
    if (iso !== shown) router.replace(dayHref(iso));
  };

  const pickDay = (iso) => {
    setError(null);
    setText(dotted(iso));
    if (iso !== shown) router.replace(dayHref(iso));
  };

  return (
    <>
      {shown && (
        <div className="date-bar">
          <div className="date-bar-field">
            <label className="field-label" htmlFor="date">
              {BOOKING_LIST.date}
            </label>
            <div className="date-bar-control">
              <input
                className="text-field"
                id="date"
                type="text"
                inputMode="numeric"
                autoComplete="off"
                value={text}
                aria-describedby={error ? 'date-error' : undefined}
                aria-invalid={error ? true : undefined}
                onChange={(e) => setText(e.target.value)}
                onBlur={() => {
                  // focus taken by the idle warning, or by hiding the page (AdminIdle), commits nothing: a new day
                  // would be read, and that request extends the sign-in without anyone there
                  if (!document.querySelector('dialog[open], .admin-page-hidden')) commit();
                }}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') {
                    e.preventDefault();
                    commit();
                  }
                }}
              />
              <DayPickerPopup date={shown} onPick={pickDay} />
            </div>
            <FieldError id="date-error">{error}</FieldError>
          </div>
          <div className="date-bar-nav">
            <p className="date-bar-links">
              <TextLink href={dayHref(addDays(shown, -1))} replace>
                {BOOKING_LIST.previousDay}
              </TextLink>
              <TextLink href={dayHref(addDays(shown, 1))} replace>
                {BOOKING_LIST.nextDay}
              </TextLink>
              {today && (
                <TextLink href={dayHref(today)} replace onClick={goToday}>
                  {BOOKING_LIST.today}
                </TextLink>
              )}
            </p>
            {cancelledCount !== null && (
              <label className="show-cancelled">
                <input type="checkbox" checked={showCancelled} onChange={toggleCancelled} />
                {BOOKING_LIST.showCancelled(cancelledCount)}
              </label>
            )}
          </div>
        </div>
      )}
      {result.status === 'failed' && <Notice>{BOOKING_LIST.failed}</Notice>}
      {result.data && result.data.windows.length === 0 && (
        <p className="session-groups-none">{BOOKING_LIST.noSessions}</p>
      )}
      {result.data && result.data.windows.length > 0 && (
        <div className="session-groups">
          {result.data.windows.map((w) => (
            <SessionGroup key={w.id} session={w} showCancelled={showCancelled} />
          ))}
        </div>
      )}
    </>
  );
}
