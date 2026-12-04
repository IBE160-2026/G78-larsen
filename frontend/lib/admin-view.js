// The Administrator's view state (spec-admin-phone-goal-b, Lisa 2026-12-03): the one home for choices that only change
// how the Administrator pages show what they already have, never what is stored or where the page is.
//
// - "Show cancelled" on the Booking list lives in `sessionStorage`, so it is kept per tab across days and Booking list
//   ↔ Outbox, and disappears with the tab. No `localStorage`, no cookie.
// - `forgetAdminView()` runs before Sign out leaves and before a new sign-in opens the Booking list, so every
//   sign-in starts with the default view (cancelled Bookings hidden).
// - Call these only inside effects or event handlers: `sessionStorage` does not exist while rendering on the server.
//   Storage that is blocked or full is ignored: the choice then lives in memory for as long as the page does.
const SHOW_CANCELLED = 'admin:show-cancelled';
let memory = null; // the choice when storage is blocked: null (never set), true or false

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

/** Forget every Administrator view choice (Sign out, and a new sign-in). */
export function forgetAdminView() {
  memory = null;
  try {
    window.sessionStorage.removeItem(SHOW_CANCELLED);
  } catch {
    // nothing stored
  }
}
