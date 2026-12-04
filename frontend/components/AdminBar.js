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
// `lib/admin-view` ("Show cancelled"), so the next sign-in starts with the default view.
import Link from 'next/link';
import { useRef, useState } from 'react';
import Notice from './Notice';
import { forgetAdminView } from '@/lib/admin-view';
import { ApiError, api } from '@/lib/api';
import { ADMIN } from '@/lib/copy';

export const SIGN_IN_PATH = '/admin/sign-in';

const LINKS = [
  { key: 'bookings', href: '/admin/bookings', text: ADMIN.bookingList },
  { key: 'outbox', href: '/admin/outbox', text: ADMIN.outbox },
];

export default function AdminBar({ links = true, current }) {
  const busy = useRef(false);
  const [failed, setFailed] = useState(0);

  const signOut = async () => {
    if (busy.current) return;
    busy.current = true;
    try {
      await api('/api/admin/sign-out', { method: 'POST' });
      forgetAdminView();
      window.location.replace(SIGN_IN_PATH);
      return;
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        forgetAdminView();
        window.location.replace(SIGN_IN_PATH);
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
                  <Link href={l.href} replace aria-current={current === l.key ? 'page' : undefined}>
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
