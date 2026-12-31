'use client';

// The end of an Administrator sign-in that is idle or closed (AD-8, spec-admin-session-expiry, Lisa 2026-12-30). The
// server decides, on its own clock: 2 minutes after the last Administrator request, or about 30 seconds after the last
// Administrator tab was closed or left. This module only reports activity and closing, and warns.
//
// `AdminIdle` wraps the page while the guard has let it through:
// - Activity (pointer, key, scroll, touch) is reported with `GET /api/admin/me`, at most once per 10 s: the first at
//   once, later input in one trailing report. So the server's limit is never earlier than 2 minutes after the last
//   input. A report that got no answer is repeated at the next input.
// - One minute before the limit it asks `GET /api/admin/time-left`, which extends nothing: another tab may have been
//   active. If not, the warning opens, and the question is repeated every 10 s, so activity in another tab closes it.
//   While it is open only its button or Escape counts as activity.
// - At the limit, also when a sleeping device wakes past it, the page is hidden first and the server asked after. It
//   stays mounted while hidden: mounting it again would read the list again, and that request extends the sign-in.
// - The time is compared with the wall clock every second: a timer alone may stand still while a device sleeps.
//
// `useCloseReport` belongs to the guard and runs whatever the page shows:
// - On `pagehide` (close, reload, leaving) it sends `POST /api/admin/leave`, then tells the other Administrator tabs,
//   which answer with `/me` at once and again 2 s later, in case `leave` arrives late. A new page repeats `/me` once
//   after 2 s for the same reason (reload). A move between Booking list and Outbox is no `pagehide`.
// - Accepted: a tab the browser has frozen cannot answer, so closing another tab may sign it out.
//
// `useSignInRetry` belongs to the guard too, and runs while the "please try again" Notice shows: a phone that wakes past
// the limit asks before its network is back, so the question is repeated until the server answers (Lisa 2026-12-30).
import { useEffect, useId, useRef, useState } from 'react';
import PrimaryButton from './PrimaryButton';
import { ApiError, api } from '@/lib/api';
import { ADMIN_IDLE } from '@/lib/copy';

const LIMIT = 120_000; // only until the server has said how long is left
const WARN_BEFORE = 60_000;
const EVERY = 10_000; // between activity reports, and between questions while the warning shows
const NO_ANSWER = 10_000; // a request without an answer by then has failed
const RETRY = 3_000; // between questions while the Notice shows
const SETTLE = 2_000; // after this a `leave` sent at the same time has arrived
const CHANNEL = 'admin-tabs';
const INPUT = ['pointerdown', 'pointermove', 'keydown', 'wheel', 'scroll', 'touchstart', 'touchmove'];

const isOver = (err) => err instanceof ApiError && err.status === 401;

/** GET with a time limit. */
async function ask(path) {
  const control = new AbortController();
  const timer = setTimeout(() => control.abort(), NO_ANSWER);
  try {
    return await api(path, { signal: control.signal });
  } finally {
    clearTimeout(timer);
  }
}

/** Milliseconds left of a server answer, or null when it does not say. */
const msLeft = (data) => (Number.isFinite(data?.seconds_left) ? data.seconds_left * 1000 : null);

/**
 * Report that this tab closes, and answer for it when another one does.
 * @param {boolean} on false once the sign-in is known to be over
 * @param {() => void} onOver called when the server says so
 */
export function useCloseReport(on, onOver) {
  const over = useRef(onOver);
  useEffect(() => {
    over.current = onOver;
  });

  useEffect(() => {
    if (!on) return undefined;
    let channel = null;
    let live = true;
    const timers = new Set();
    const stay = () => {
      ask('/api/admin/me').catch((err) => {
        if (live && isOver(err)) over.current();
      });
    };
    const stayLater = () => {
      const timer = setTimeout(() => {
        timers.delete(timer);
        stay();
      }, SETTLE);
      timers.add(timer);
    };
    const open = () => {
      if (channel) return;
      channel = new BroadcastChannel(CHANNEL);
      channel.onmessage = () => {
        stay();
        stayLater();
      };
      stayLater();
    };
    const close = () => {
      timers.forEach(clearTimeout);
      timers.clear();
      if (channel) channel.close();
      channel = null;
    };
    const onPageHide = () => {
      api('/api/admin/leave', { method: 'POST', keepalive: true }).catch(() => {}); // lost: the idle limit applies
      if (channel) channel.postMessage('left');
      close();
    };
    open();
    window.addEventListener('pagehide', onPageHide);
    window.addEventListener('pageshow', open); // back from the back/forward cache; otherwise it is open already
    return () => {
      live = false;
      window.removeEventListener('pagehide', onPageHide);
      window.removeEventListener('pageshow', open);
      close();
    };
  }, [on]);
}

/**
 * While the Notice stands in for the page: ask whether the sign-in is over, when the network returns, when the page is
 * shown again and every 3 s in between, but not while it is hidden. `time-left` extends nothing, so these questions never
 * keep a sign-in alive (`useCloseReport` still answers for this tab when another one closes). An answer with time left
 * changes nothing: the Notice stays until the page is reloaded or the sign-in ends.
 * @param {boolean} on true while the Notice shows
 * @param {() => void} onOver called when the server says the sign-in is over
 */
export function useSignInRetry(on, onOver) {
  useEffect(() => {
    if (!on) return undefined;
    let live = true;
    let asking = false;
    const retry = async () => {
      if (!live || asking || document.hidden) return;
      asking = true;
      try {
        await ask('/api/admin/time-left');
      } catch (err) {
        if (live && isOver(err)) onOver();
      }
      asking = false;
    };
    const timer = setInterval(retry, RETRY);
    window.addEventListener('online', retry);
    document.addEventListener('visibilitychange', retry);
    return () => {
      live = false;
      clearInterval(timer);
      window.removeEventListener('online', retry);
      document.removeEventListener('visibilitychange', retry);
    };
  }, [on, onOver]);
}

/**
 * @param {{secondsLeft?: number, onOver: () => void, onFailed: () => void, children: React.ReactNode}} props
 *   `secondsLeft` as the guard's `/me` gave it; `onOver`: signed out; `onFailed`: no answer when one was needed
 */
export default function AdminIdle({ secondsLeft, onOver, onFailed, children }) {
  const [warning, setWarning] = useState(false);
  const [hidden, setHidden] = useState(false);
  const dialog = useRef(null);
  const stayRef = useRef(null);
  const focused = useRef(null); // what had focus when the page was hidden
  const props = useRef(null);
  useEffect(() => {
    props.current = { onOver, onFailed };
  });
  const headingId = useId();
  const textId = useId();

  useEffect(() => {
    let live = true;
    let deadline = Date.now() + (msLeft({ seconds_left: secondsLeft }) ?? LIMIT);
    let warned = false; // `warning`, readable at once by the listeners
    let concealed = false; // `hidden`, likewise
    let inputs = 0; // with `extensions`: what has happened while a question was out
    let extensions = 0;
    let lastInput = -Infinity;
    let owed = false; // the last input has not reached the server: its report is due, under way or failed
    let unreported = false;
    let reporting = false;
    let lastReport = -Infinity;
    let trailing = null;
    let asking = false;
    let lastAsked = -Infinity;
    let staying = false;

    const warn = (value) => {
      warned = value;
      setWarning(value);
    };
    const conceal = (value) => {
      if (value && !concealed) focused.current = document.activeElement;
      concealed = value;
      setHidden(value);
    };
    const end = (how) => {
      if (!live) return;
      live = false;
      props.current[how]();
    };
    /** The server has just extended the sign-in: the page is shown, without a warning. */
    const extended = (data) => {
      deadline = Date.now() + (msLeft(data) ?? LIMIT);
      extensions += 1;
      lastAsked = -Infinity;
      warn(false);
      conceal(false);
    };

    const report = async () => {
      if (!live || reporting || !unreported) return;
      const wait = lastReport + EVERY - Date.now();
      if (wait > 0) {
        if (trailing === null) {
          trailing = setTimeout(() => {
            trailing = null;
            report();
          }, wait);
        }
        return;
      }
      reporting = true;
      unreported = false;
      const covers = inputs;
      lastReport = Date.now();
      try {
        const data = await ask('/api/admin/me');
        if (covers === inputs) owed = false;
        if (live) extended(data);
      } catch (err) {
        if (isOver(err)) end('onOver');
        // no answer: the next input reports again
      }
      reporting = false;
      report();
    };

    /** Someone is active, and the server does not know yet. A failed report counts for 10 s after its input. */
    const reportPending = () => reporting || trailing !== null || (owed && Date.now() - lastInput < EVERY);

    const askTimeLeft = async () => {
      asking = true;
      lastAsked = Date.now();
      const before = inputs + extensions;
      const pending = reportPending();
      let left = null;
      try {
        left = msLeft(await ask('/api/admin/time-left'));
      } catch (err) {
        if (isOver(err)) end('onOver');
      }
      asking = false;
      if (!live) return;
      // an answer that overlaps a report is out of date: it may give more time, but neither less nor a warning
      const outdated = pending || reportPending() || inputs + extensions !== before;
      if (left !== null) {
        deadline = outdated ? Math.max(deadline, Date.now() + left) : Date.now() + left;
      } else if (Date.now() >= deadline) {
        end('onFailed');
        return;
      }
      if (deadline > Date.now()) conceal(false);
      if (deadline - Date.now() > WARN_BEFORE) {
        warn(false);
        lastAsked = -Infinity; // the next warning time asks at once
      } else if (outdated) {
        lastAsked = -Infinity; // ask again at the next tick, when the report may be through
      } else {
        warn(true);
      }
    };

    const tick = () => {
      if (!live) return;
      const left = deadline - Date.now();
      if (left > WARN_BEFORE) return;
      if (left <= 0) conceal(true);
      if (asking || staying) return;
      if (left <= 0 || Date.now() - lastAsked >= EVERY) askTimeLeft();
    };

    const onInput = () => {
      if (warned || concealed) return;
      if (Date.now() >= deadline) {
        tick(); // a device woken by this input: the time is up already
        return;
      }
      inputs += 1;
      lastInput = Date.now();
      owed = true;
      unreported = true;
      report();
    };

    /** The warning's button or Escape. */
    const stay = async () => {
      if (!live || staying) return;
      staying = true;
      inputs += 1;
      try {
        const data = await ask('/api/admin/me');
        if (live) extended(data);
      } catch (err) {
        end(isOver(err) ? 'onOver' : 'onFailed');
      }
      staying = false;
    };
    stayRef.current = stay;

    // Escape is taken here, before anything on the page under the warning (an open calendar) can act on it
    const onEscape = (e) => {
      if (!warned || e.key !== 'Escape') return;
      e.preventDefault();
      e.stopImmediatePropagation();
      stay();
    };

    const options = { capture: true, passive: true }; // capture: a table scrolling in its own box counts too
    window.addEventListener('keydown', onEscape, true);
    INPUT.forEach((type) => window.addEventListener(type, onInput, options));
    document.addEventListener('visibilitychange', tick);
    window.addEventListener('focus', tick);
    const timer = setInterval(tick, 1000);
    return () => {
      live = false;
      clearInterval(timer);
      clearTimeout(trailing);
      window.removeEventListener('keydown', onEscape, true);
      INPUT.forEach((type) => window.removeEventListener(type, onInput, options));
      document.removeEventListener('visibilitychange', tick);
      window.removeEventListener('focus', tick);
    };
    // one sign-in check of the guard, one run: a new check mounts this component again
  }, [secondsLeft]);

  // shown again after a check at the limit: hiding took focus away from the element that had it. Before the
  // warning's effect: when both change at once, the dialog must find focus restored, to return it there.
  useEffect(() => {
    if (hidden || !focused.current) return;
    if (document.activeElement === document.body) focused.current.focus({ preventScroll: true });
    focused.current = null;
  }, [hidden]);

  // The native modal: focus goes to its only button, and `close()` returns it to where it was.
  useEffect(() => {
    const el = dialog.current;
    if (warning && !el.open) el.showModal();
    if (!warning && el.open) el.close();
  }, [warning]);

  return (
    <>
      <div className={hidden ? 'admin-page-hidden' : 'admin-page'}>{children}</div>
      <dialog
        className="admin-idle"
        ref={dialog}
        aria-labelledby={headingId}
        aria-describedby={textId}
        onCancel={(e) => {
          e.preventDefault(); // a close request other than Escape, such as Back on Android
          stayRef.current();
        }}
      >
        {warning && (
          <>
            <h2 id={headingId} className="admin-idle-heading">
              {ADMIN_IDLE.heading}
            </h2>
            <p id={textId}>{ADMIN_IDLE.text}</p>
            <PrimaryButton onClick={() => stayRef.current()}>{ADMIN_IDLE.stay}</PrimaryButton>
          </>
        )}
      </dialog>
    </>
  );
}
