'use client';

// The Administrator bar (UX-DR3, UX-DR30; DESIGN.md, Components): full width in --color-bar, the name on the left.
// On Sign-in it shows the name only (`links={false}`); on every other Administrator page it holds Booking list,
// Outbox and Sign out, with `current` marking the page shown (aria-current).
//
// The whole Administrator session keeps one history entry (AD-27): the bar's links replace it instead of adding one,
// as do sign-in and every day change on the Booking list. Chrome on Android shows a stored screenshot of each entry
// while the Back swipe runs, so an entry left behind would show guest data after Sign out. Back therefore does not
// move between Booking list and Outbox; after Sign out it leaves for the page before Sign-in.
//
// Sign out (FR-15) calls `POST /api/admin/sign-out` and replaces the page with Sign-in loaded as a new document
// (`window.location.replace`), so the signed-in document ends and neither the page nor the browser's Back reaches an
// Administrator page with the old sign-in. Caddy sends `no-store` on Administrator pages, which asks the browser to
// keep no copy of them either (AD-27); a browser may still restore one from its back/forward cache, so
// `AdminGuard`'s `pageshow` re-check stays the backstop. A 401 means it is already over, so it also goes to Sign-in the same way; any other
// failure keeps the page and shows a Notice under the bar. Both ways out first forget the view choices of
// `lib/admin-view` ("Show cancelled", the last day), so the next sign-in starts with the default view.
//
// The Booking list link returns to the last day the Booking list showed in this tab (spec-b2-booking-list-remembers-day,
// Lisa 2026-12-03): Back cannot, since the session keeps one entry. Its `href` stays the bare path (server render, and
// a new tab opens today); a plain click reads the day at that moment and replaces the entry with that day's address.
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useRef, useState } from 'react';
import Notice from './Notice';
import { forgetAdminView, readLastDay } from '@/lib/admin-view';
import { ApiError, api } from '@/lib/api';
import { ADMIN } from '@/lib/copy';

export const SIGN_IN_PATH = '/admin/sign-in';

/** The sign-in is over (Sign out, or a 401 on any Administrator request): forget the view choices, load Sign-in. */
export function leaveForSignIn() {
  forgetAdminView();
  window.location.replace(SIGN_IN_PATH);
}

const LINKS = [
  { key: 'bookings', href: '/admin/bookings', text: ADMIN.bookingList },
  { key: 'outbox', href: '/admin/outbox', text: ADMIN.outbox },
];

/** A click the browser would handle itself (new tab or window, download) instead of a plain left click. */
const ownClick = (e) => e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey;

export default function AdminBar({ links = true, current }) {
  const router = useRouter();
  const busy = useRef(false);
  const [failed, setFailed] = useState(0);

  // the Booking list link: the last day shown in this tab, or today when there is none
  const toLastDay = (href) => (e) => {
    if (ownClick(e)) return;
    const day = readLastDay();
    if (!day) return; // the bare path: Link's own replace
    e.preventDefault();
    router.replace(`${href}?date=${day}`);
  };

  const signOut = async () => {
    if (busy.current) return;
    busy.current = true;
    try {
      await api('/api/admin/sign-out', { method: 'POST' });
      leaveForSignIn();
      return;
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        leaveForSignIn();
        return;
      }
      setFailed((n) => n + 1);
    }
    busy.current = false;
  };

  return (
    <>
      <header className="admin-bar">
        <span className="admin-bar-name">{ADMIN.name}</span>
        {links && (
          <nav aria-label={ADMIN.nav}>
            <ul className="admin-bar-links">
              {LINKS.map((l) => (
                <li key={l.key}>
                  <Link
                    href={l.href}
                    replace
                    onClick={l.key === 'bookings' ? toLastDay(l.href) : undefined}
                    aria-current={current === l.key ? 'page' : undefined}
                  >
                    {l.text}
                  </Link>
                </li>
              ))}
              <li>
                <button type="button" className="link-button" onClick={signOut}>
                  {ADMIN.signOut}
                </button>
              </li>
            </ul>
          </nav>
        )}
      </header>
      {failed > 0 && (
        <div className="admin-notice">
          <Notice focusKey={failed}>{ADMIN.signOutFailed}</Notice>
        </div>
      )}
    </>
  );
}
