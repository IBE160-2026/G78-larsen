'use client';

// Give up seats for a voucher (FR-27, AD-9, AD-29, AD-30, UX-DR40): the confirming step of the Voucher Change and its
// result, at `/manage/[reference]/voucher`. Modelled on MoveSeats, without a date or session.
//
// - The Booking (`kind` seats), its key in the slot `draft:change:<reference>:voucher`, focus and the idempotent submit
//   are useChangeStep's shared rules.
// - The question reuses the Seat picker (1 to the Booking's Seats; left out for a Booking of 1 Seat). Once a number is
//   chosen, the shared ConfirmingStep states what will happen: the Seats given up, the Seats left (only when some
//   remain), the Voucher value (Seats x the Booking's own price per Seat) and the last valid date (the Booking's
//   `voucher_last_valid_date`: one year ahead, or the date of a Voucher that paid the Booking, so giving up never
//   renews a Voucher); nothing changes until the Guest confirms.
// - A refusal reuses the move texts (`moveRefusal`) and keeps the choice. After `booking_changed`, `invalid_key` or
//   `booking_cancelled` (the Booking was cancelled from another tab) the choice is cleared and the step opens fresh, so
//   a cancelled state replaces the step.
// - A cancelled Booking (all Seats given up; a reload of the result page) shows the Manage page's cancelled text in a
//   Notice and no step.
// - On success the page shows the result: "Seats given up", whether the Booking was changed or cancelled, that the
//   Voucher code is in the email, the email under "Sent by email:" (ChangeResult), then "Back to your booking". The
//   code reaches this page only inside the email body.
// No clock is read here: dates and times come from the API (AD-4).
import { useState } from 'react';
import ChangeResult from './ChangeResult';
import ConfirmingStep from './ConfirmingStep';
import GuestShell from './GuestShell';
import NotAvailable from './NotAvailable';
import Notice from './Notice';
import SeatPicker from './SeatPicker';
import TextLink from './TextLink';
import Wordmark from './Wordmark';
import useChangeStep from './useChangeStep';
import { MANAGE, VOUCHER, moveRefusal, seatsWord } from '@/lib/copy';
import { clockTime, longDate } from '@/lib/dates';
import { nok } from '@/lib/venue-format';

const ACTION = 'voucher';

export default function GiveUpSeats({ reference }) {
  const [seats, setSeats] = useState(null);
  const { load, b, open, busy, refusal, cutoffAt, result, heading, resultHeading, submit } = useChangeStep({
    reference,
    kind: 'seats',
    action: ACTION,
    refusalOf: moveRefusal,
    reloadCodes: ['booking_cancelled'],
    onLoaded: (booking) => {
      if (booking.seats === 1) setSeats(1);
    },
    onReset: () => setSeats(null),
  });

  const oneSeat = b ? b.seats === 1 : false;
  const ready = open && Number.isInteger(seats) && seats >= 1 && seats <= b.seats;

  const confirm = () => {
    if (!ready) return;
    submit('/seats/voucher', { seats });
  };

  if (load.status === 'not_available') return <NotAvailable />;

  if (result) {
    const cancelled = result.booking.status === 'cancelled';
    return (
      <GuestShell rail={<Wordmark />}>
        <title>{`${VOUCHER.resultHeading} – Saunalöyly`}</title>
        <div className="col page-text">
          <h1 className="heading-xl heading-success" tabIndex={-1} ref={resultHeading}>
            {VOUCHER.resultHeading}
          </h1>
          <p className="after-heading">{cancelled ? VOUCHER.resultCancelled : VOUCHER.resultChanged}</p>
          <p className="move-new-reference">{VOUCHER.codeInEmail}</p>
          <ChangeResult emails={result.emails} />
          <p className="move-result-back">
            <TextLink href={`/manage/${encodeURIComponent(reference)}`}>{VOUCHER.backToBooking}</TextLink>
          </p>
        </div>
      </GuestShell>
    );
  }

  const cutoffText = () => MANAGE.cutoffPassed();
  const shownCutoff = cutoffAt || (b && b.status === 'active' && !b.change_allowed ? b.cutoff_at : null);
  const cancelledAt = b && b.status === 'cancelled' && b.cancelled_at ? b.cancelled_at : null;
  const some = b && Number.isInteger(seats) && seats < b.seats;
  // the Booking's own price per Seat (AD-13): its total over its Seats
  const value = b && Number.isInteger(seats) ? seats * (b.total_ore / b.seats) : 0;

  return (
    <GuestShell rail={<Wordmark />} mainClass="book">
      {load.status !== 'loading' && (
        <h1 className="heading-xl" tabIndex={-1} ref={heading}>
          {VOUCHER.heading}
        </h1>
      )}
      <p className="back">
        <TextLink href={`/manage/${encodeURIComponent(reference)}`}>{VOUCHER.back}</TextLink>
      </p>
      {refusal && (
        <div className="move-notice">
          <Notice focusKey={refusal.n}>{refusal.text}</Notice>
        </div>
      )}
      {load.status === 'failed' && <div className="move-notice"><Notice>{MANAGE.loadFailed}</Notice></div>}
      {shownCutoff && <div className="move-notice"><Notice>{cutoffText()}</Notice></div>}
      {cancelledAt && (
        <div className="move-notice">
          <Notice>{MANAGE.cancelled(longDate(cancelledAt.slice(0, 10)), clockTime(cancelledAt))}</Notice>
        </div>
      )}
      {open && (
        <>
          {!oneSeat && (
            <div className="move-seats">
              <SeatPicker seats={seats} onChange={setSeats} max={b.seats} legend={VOUCHER.seatsQuestion} />
            </div>
          )}
          {ready && (
            <ConfirmingStep
              heading={VOUCHER.summaryHeading}
              rows={[
                { label: VOUCHER.seatsGivenUp, value: seatsWord(seats) },
                ...(some ? [{ label: VOUCHER.seatsLeftInBooking, value: seatsWord(b.seats - seats) }] : []),
                { label: VOUCHER.value, value: nok(value) },
                { label: VOUCHER.validUntil, value: longDate(b.voucher_last_valid_date) },
              ]}
              confirmLabel={VOUCHER.confirm(seats)}
              onConfirm={confirm}
              busy={busy}
            >
              <p className="move-note">{VOUCHER.noMoney}</p>
              <p className="move-note">{VOUCHER.nothingYet}</p>
            </ConfirmingStep>
          )}
        </>
      )}
    </GuestShell>
  );
}
