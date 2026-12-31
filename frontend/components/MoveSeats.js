'use client';

// Move seats (FR-26, AD-9, AD-29, UX-DR17-19/40): the confirming step of the Seat move and its result, at
// `/manage/[reference]/move`.
//
// - The Booking (`kind` seats), its key in the slot `draft:change:<reference>:move`, focus and the idempotent submit
//   are useChangeStep's shared rules.
// - The questions reuse the Seat picker (1 to the Booking's Seats; left out for a Booking of 1 Seat), the Date
//   calendar and the Session list of Book seats, fed by `GET /api/windows`. The Booking's own session is a disabled
//   row, "Your current session" (Lisa, 2026-11-24). Once a number and a session are chosen, the shared
//   ConfirmingStep states what will happen; nothing changes until the Guest confirms.
// - A refusal shows a Notice from `moveRefusal` (lib/copy.js) and keeps the choices; after `no_seat_free` the date's
//   Sessions are read again. After `booking_changed` or `invalid_key` the choices are cleared and the step opens
//   fresh. `booking_cancelled` keeps the choices (the "please try again" Notice).
// - On success the page shows the result: "Seats moved", the line, the new reference of a split, and every email the
//   Change sent under "Sent by email:" (ChangeResult), then "Back to your booking" to its Manage page (Lisa,
//   2026-11-24).
// No clock is read here: dates and times come from the API (AD-4).
import { useCallback, useEffect, useState } from 'react';
import ChangeResult from './ChangeResult';
import ConfirmingStep from './ConfirmingStep';
import DateCalendar from './DateCalendar';
import GuestShell from './GuestShell';
import NotAvailable from './NotAvailable';
import Notice from './Notice';
import SeatPicker from './SeatPicker';
import SessionList, { availability } from './SessionList';
import TextLink from './TextLink';
import Wordmark from './Wordmark';
import useChangeStep from './useChangeStep';
import { api } from '@/lib/api';
import { BOOK, MANAGE, MOVE, moveRefusal, seatsWord } from '@/lib/copy';
import { clockTime, dotted, longDate, monthOf, parseDotted } from '@/lib/dates';

const ACTION = 'move';

const when = (date, w) => `${longDate(date)}, ${clockTime(w.start)}–${clockTime(w.end)}`;

export default function MoveSeats({ reference }) {
  const [windowsKey, setWindowsKey] = useState(0); // a re-read of the Sessions after `no_seat_free`
  const [facts, setFacts] = useState(null); // {today, horizon_end, horizon_days, dates}
  const [date, setDate] = useState(null);
  const [text, setText] = useState('');
  const [dateError, setDateError] = useState(null);
  const [month, setMonth] = useState(null);
  const [seats, setSeats] = useState(null);
  const [windowId, setWindowId] = useState(null);
  const [windows, setWindows] = useState([]);
  const [listing, setListing] = useState('idle');
  const { load, b, open, reloadKey, busy, refusal, cutoffAt, result, heading, resultHeading, submit } = useChangeStep({
    reference,
    kind: 'seats',
    action: ACTION,
    refusalOf: moveRefusal,
    onLoaded: (booking) => {
      if (booking.seats === 1) setSeats(1);
    },
    onReset: () => {
      setDate(null);
      setText('');
      setMonth(null);
      setWindowId(null);
      setSeats(null);
    },
    onStay: (code) => {
      if (code === 'no_seat_free') setWindowsKey((k) => k + 1); // Seats left changed: read the Sessions again
    },
  });

  const oneSeat = b ? b.seats === 1 : false;

  // The Windows: the time facts and bookable dates always, the chosen date's Sessions once a date is chosen.
  useEffect(() => {
    if (!open) return undefined;
    const controller = new AbortController();
    if (date) setListing('loading');
    api(`/api/windows${date ? `?date=${encodeURIComponent(date)}` : ''}`, { signal: controller.signal })
      .then((body) => {
        if (controller.signal.aborted) return;
        setFacts({ today: body.today, horizon_end: body.horizon_end, horizon_days: body.horizon_days,
          dates: body.dates });
        setWindows(body.windows || []);
        setListing(date ? 'ok' : 'idle');
      })
      .catch(() => {
        if (!controller.signal.aborted) setListing('failed');
      });
    return () => controller.abort();
  }, [open, date, reloadKey, windowsKey]);

  // After a re-read, a chosen session that no longer has room for the chosen Seats is no longer chosen.
  useEffect(() => {
    const w = windows.find((x) => x.id === windowId);
    if (w && !availability(w, seats).open) setWindowId(null);
    // only a new read decides (deliberately not keyed on the choices)
  }, [windows]);

  const pickDate = useCallback((iso) => {
    setDateError(null);
    setText(dotted(iso));
    setMonth(monthOf(iso));
    if (iso === date) return;
    setDate(iso);
    setWindowId(null);
  }, [date]);

  const commitText = () => {
    const typed = text.trim();
    if (!typed) {
      setDateError(null);
      setDate(null);
      setWindowId(null);
      return;
    }
    const iso = parseDotted(typed);
    if (!iso) {
      setDateError(BOOK.dateFormat);
      return;
    }
    if (facts && !facts.dates.includes(iso)) {
      setDateError(BOOK.dateNotBookable);
      return;
    }
    pickDate(iso);
  };

  const chooseSeats = (n) => {
    setSeats(n);
    const w = windows.find((x) => x.id === windowId);
    if (w && !availability(w, n).open) setWindowId(null);
  };

  const target = windows.find((x) => x.id === windowId && x.id !== b?.window.id);
  const ready = open && Number.isInteger(seats) && target && availability(target, seats).open;

  const confirm = () => {
    if (!ready) return;
    submit('/seats/move', { window_id: target.id, seats });
  };

  if (load.status === 'not_available') return <NotAvailable />;

  if (result) {
    const moved = result.new_booking;
    return (
      <GuestShell rail={<Wordmark />}>
        <title>{`${MOVE.resultHeading} – Saunalöyly`}</title>
        <div className="col page-text">
          <h1 className="heading-xl heading-success" tabIndex={-1} ref={resultHeading}>
            {MOVE.resultHeading}
          </h1>
          <p className="after-heading">{MOVE.resultLine}</p>
          {moved && <p className="move-new-reference">{MOVE.newReference(moved.reference)}</p>}
          <ChangeResult emails={result.emails} />
          <p className="move-result-back">
            <TextLink href={`/manage/${encodeURIComponent(reference)}`}>{MOVE.backToBooking}</TextLink>
          </p>
        </div>
      </GuestShell>
    );
  }

  const cutoffText = () => MANAGE.cutoffPassed();
  const shownCutoff = cutoffAt || (b && b.status === 'active' && !b.change_allowed ? b.cutoff_at : null);
  // "Seats left in this booking" only for a split; a full move takes the whole Booking along (Lisa, 2026-11-24)
  const split = b && Number.isInteger(seats) && seats < b.seats;

  return (
    <GuestShell rail={<Wordmark />} mainClass="book">
      {load.status !== 'loading' && (
        <h1 className="heading-xl" tabIndex={-1} ref={heading}>
          {MOVE.heading}
        </h1>
      )}
      <p className="back">
        <TextLink href={`/manage/${encodeURIComponent(reference)}`}>{MOVE.back}</TextLink>
      </p>
      {refusal && (
        <div className="move-notice">
          <Notice focusKey={refusal.n}>{refusal.text}</Notice>
        </div>
      )}
      {load.status === 'failed' && <div className="move-notice"><Notice>{MANAGE.loadFailed}</Notice></div>}
      {shownCutoff && <div className="move-notice"><Notice>{cutoffText()}</Notice></div>}
      {open && (
        <>
          {!oneSeat && (
            <div className="move-seats">
              <SeatPicker seats={seats} onChange={chooseSeats} max={b.seats} legend={MOVE.seatsQuestion} />
            </div>
          )}
          <div className="book-cols">
            <DateCalendar
              facts={facts}
              date={date}
              month={month ?? (facts ? monthOf(facts.today) : null)}
              onMonth={setMonth}
              text={text}
              onText={setText}
              onCommitText={commitText}
              onPick={pickDate}
              error={dateError}
              readFailed={!facts && listing === 'failed'}
              label={MOVE.dateQuestion}
            />
            <div className="book-rest">
              <SessionList
                date={date}
                seats={seats}
                status={listing}
                windows={windows}
                nearest={null}
                windowId={windowId}
                onChoose={setWindowId}
                currentWindowId={b.window.id}
              />
            </div>
          </div>
          {ready && (
            <ConfirmingStep
              heading={MOVE.summaryHeading}
              rows={[
                { label: MOVE.seatsMoved, value: seatsWord(seats) },
                { label: MOVE.from, value: when(b.window.date, b.window) },
                { label: MOVE.to, value: when(date, target) },
                ...(split ? [{ label: MOVE.seatsLeftInBooking, value: seatsWord(b.seats - seats) }] : []),
              ]}
              confirmLabel={MOVE.confirm(seats)}
              onConfirm={confirm}
              busy={busy}
            >
              <p className="move-note">{MOVE.nothingYet}</p>
            </ConfirmingStep>
          )}
        </>
      )}
    </GuestShell>
  );
}
