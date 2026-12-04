// The Administrator's view state (spec-admin-phone-goal-b, spec-b2-booking-list-remembers-day, Lisa 2026-12-03): the
// one home for choices that only change how the Administrator pages show what they already have, never what is stored.
//
// - "Show cancelled" on the Booking list lives in `sessionStorage`, so it is kept per tab across days and Booking list
//   ↔ Outbox, and disappears with the tab. No `localStorage`, no cookie.
// - The last day the Booking list showed lives there too, so the Administrator bar's Booking list link returns to it
//   (the session keeps one history entry, AD-27, so Back cannot).
// - `forgetAdminView()` runs before Sign out leaves and before a new sign-in opens the Booking list, so every
//   sign-in starts with the default view (cancelled Bookings hidden, today's Booking list).
// - Call these only inside effects or event handlers: `sessionStorage` does not exist while rendering on the server.
//   Storage that is blocked or full is ignored: the choice then lives in memory for as long as the page does.
const SHOW_CANCELLED = 'admin:show-cancelled';
const LAST_DAY = 'admin:last-day';
const ISO = /^\d{4}-\d{2}-\d{2}$/;
let memory = null; // the choice when storage is blocked: null (never set), true or false
let memoryDay = null; // the last day when storage is blocked: null or yyyy-mm-dd

/** @returns {boolean} whether cancelled Bookings are shown on the Booking list */
export function readShowCancelled() {
  try {
    const value = window.sessionStorage.getItem(SHOW_CANCELLED);
    if (value !== null) return value === 'true';
  } catch {
    // blocked: the in-memory choice below
  }
  return memory === true;
}

/** Keep the "Show cancelled" choice for this tab. */
export function writeShowCancelled(on) {
  memory = Boolean(on);
  try {
    window.sessionStorage.setItem(SHOW_CANCELLED, on ? 'true' : 'false');
  } catch {
    // blocked: kept in memory only
  }
}

/** @returns {string|null} the last day the Booking list showed in this tab (yyyy-mm-dd), or null */
export function readLastDay() {
  try {
    const value = window.sessionStorage.getItem(LAST_DAY);
    if (value !== null) return ISO.test(value) ? value : null;
  } catch {
    // blocked: the in-memory day below
  }
  return memoryDay;
}

/** Keep the day the Booking list shows (yyyy-mm-dd) for this tab. */
export function writeLastDay(iso) {
  if (!ISO.test(iso)) return;
  memoryDay = iso;
  try {
    window.sessionStorage.setItem(LAST_DAY, iso);
  } catch {
    // blocked: kept in memory only
  }
}

/** Forget every Administrator view choice (Sign out, and a new sign-in). */
export function forgetAdminView() {
  memory = null;
  memoryDay = null;
  try {
    window.sessionStorage.removeItem(SHOW_CANCELLED);
    window.sessionStorage.removeItem(LAST_DAY);
  } catch {
    // nothing stored
  }
}
