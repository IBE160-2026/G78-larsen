'use client';

// The shared logic of the four Change pages (MoveSeats, MovePrivateSauna, GiveUpSeats, CancelPrivateSauna; AD-9,
// AD-29, retro F2). The pages keep their questions, listings, confirming rows and result screens; this hook keeps:
//
// - Reading the Booking with this browser's session from `GET /api/manage/{reference}` (again after a reload refusal).
//   A 404, and a Booking of the other `kind` (the API refuses it as a route of the other kind), are "This page is not
//   available." (FR-20); any other failure keeps the previous Booking and shows `MANAGE.loadFailed` on the page.
// - The idempotency key in the slot `draft:change:<reference>:<action>` (lib/draft.js): made when the step opens,
//   reused on a reload, deleted on success, on every refusal except `503 try_again` (and no answer at all), and when
//   the Guest leaves the step.
// - Focus: on a direct load (no focus move from FocusMover) the page heading takes focus when nothing else has it; on
//   success the result h1 does.
// - `submit(path, body)`: the idempotent POST to `/api/manage/{reference}{path}` with the Booking's `version` added,
//   once at a time. A refusal is mapped by the page's `refusalOf` (`moveRefusal` / `wholeMoveRefusal`): 404 is "not
//   available"; `cutoff_passed` shows the Cutoff (from `facts.cutoff_at`, else the Booking's); a `reload` refusal, and
//   the page's `reloadCodes`, reset the page's choices (`onReset`) and read the Booking again with a new key; any other
//   code keeps the choices and calls `onStay(code)` for the page's own re-reads. Every refusal but a 404 and the Cutoff
//   shows a Notice whose new `n` moves focus to it.
// Callbacks are read through a ref, so pages may pass inline functions without re-reading the Booking.
import { useEffect, useRef, useState } from 'react';
import { ApiError, api } from '@/lib/api';
import { changeKey, dropChangeKey } from '@/lib/draft';

export default function useChangeStep({ reference, kind, action, refusalOf, reloadCodes = [], onLoaded, onReset,
  onStay }) {
  const [load, setLoad] = useState({ status: 'loading', booking: null });
  const [reloadKey, setReloadKey] = useState(0);
  const [busy, setBusy] = useState(false);
  const [refusal, setRefusal] = useState(null); // {text, n}: a new `n` moves focus to the Notice
  const [cutoffAt, setCutoffAt] = useState(null);
  const [result, setResult] = useState(null);
  const sending = useRef(false);
  const heading = useRef(null);
  const resultHeading = useRef(null);
  const calls = useRef(null);
  calls.current = { kind, action, refusalOf, reloadCodes, onLoaded, onReset, onStay };

  const b = load.booking;
  const open = Boolean(b && b.status === 'active' && b.change_allowed && !cutoffAt);

  // Read the Booking (again after a reload refusal). The step's key is made when it opens.
  useEffect(() => {
    const controller = new AbortController();
    const c = calls.current;
    api(`/api/manage/${encodeURIComponent(reference)}`, { signal: controller.signal })
      .then((booking) => {
        if (controller.signal.aborted) return;
        if (booking.kind !== c.kind) {
          setLoad({ status: 'not_available', booking: null });
          return;
        }
        if (booking.status === 'active' && booking.change_allowed) changeKey(reference, c.action);
        setLoad({ status: 'ok', booking });
        if (calls.current.onLoaded) calls.current.onLoaded(booking);
      })
      .catch((err) => {
        if (controller.signal.aborted) return;
        setLoad((prev) => ({
          status: err instanceof ApiError && err.status === 404 ? 'not_available' : 'failed',
          booking: prev.booking,
        }));
      });
    return () => controller.abort();
  }, [reference, reloadKey]);

  // Leaving the step deletes its key (a reload does not run this, so a reload reuses it).
  useEffect(() => {
    const a = calls.current.action;
    return () => dropChangeKey(reference, a);
  }, [reference]);

  // A direct load (a reload) gets no focus move from FocusMover; the heading takes focus when nothing else has it.
  useEffect(() => {
    const el = document.activeElement;
    if (load.status !== 'loading' && heading.current && (!el || el === document.body)) heading.current.focus();
  }, [load.status]);

  useEffect(() => {
    if (result && resultHeading.current) resultHeading.current.focus();
  }, [result]);

  const notAvailable = () => setLoad({ status: 'not_available', booking: null });

  const submit = async (path, body) => {
    if (sending.current) return;
    sending.current = true;
    setBusy(true);
    const c = calls.current;
    const key = changeKey(reference, c.action);
    try {
      const answer = await api(`/api/manage/${encodeURIComponent(reference)}${path}`, {
        method: 'POST',
        body: { ...body, version: b.version },
        idempotencyKey: key,
      });
      dropChangeKey(reference, c.action);
      setRefusal(null);
      setResult(answer);
    } catch (err) {
      const status = err instanceof ApiError ? err.status : 0;
      const code = err instanceof ApiError ? err.code : 'unavailable';
      const errFacts = err instanceof ApiError ? err.facts : {};
      if (status !== 0 && status !== 503) dropChangeKey(reference, c.action); // no answer, or try_again: same key
      if (status === 404) {
        notAvailable();
      } else {
        const r = c.refusalOf(code, errFacts);
        if (r.kind === 'cutoff') {
          setCutoffAt(typeof errFacts.cutoff_at === 'string' ? errFacts.cutoff_at : b.cutoff_at);
          setRefusal(null);
        } else {
          if (r.kind === 'reload' || c.reloadCodes.includes(code)) {
            // a fresh step: the Booking is read again and a new key is made when it opens
            if (c.onReset) c.onReset();
            setReloadKey((k) => k + 1);
          } else if (c.onStay) {
            c.onStay(code);
          }
          setRefusal((prev) => ({ text: r.text, n: (prev?.n ?? 0) + 1 }));
        }
      }
    }
    sending.current = false;
    setBusy(false);
  };

  return { load, b, open, reloadKey, busy, refusal, setRefusal, cutoffAt, result, heading, resultHeading,
    notAvailable, submit };
}
