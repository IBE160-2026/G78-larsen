'use client';

// The guard of every Administrator page except Sign-in (UX-DR30, UJ-3). It asks `GET /api/admin/me` when the page
// mounts and again on `pageshow` (a page restored by the browser's Back from its cache), and renders nothing until
// that answers 200. A 401 (anonymous, signed out, or a sign-in that has ended) replaces the page with Sign-in,
// loaded as a new document, with no other copy. It never creates a session (AD-8): only Sign-in and Book seats do.
// Any other failure shows the "please try again" Notice, and `useSignInRetry` then goes to Sign-in as soon as the server
// says the sign-in is over. The server checks the role on every Administrator request
// anyway (AD-10).
//
// Inside it, `AdminIdle` ends an idle sign-in on screen, after a warning, and `useCloseReport` tells the server when
// this tab closes (AD-8, spec-admin-session-expiry).
import { useCallback, useEffect, useState } from 'react';
import { leaveForSignIn } from './AdminBar';
import AdminIdle, { useCloseReport, useSignInRetry } from './AdminIdle';
import Notice from './Notice';
import { ApiError, api } from '@/lib/api';

export default function AdminGuard({ children }) {
  // 'checking' | 'ok' | 'failed' | 'over'; `was`: the page was on screen before it failed, so focus was in it
  const [state, setState] = useState({ status: 'checking' });

  const over = useCallback(() => {
    setState({ status: 'over' });
    leaveForSignIn();
  }, []);
  const failed = useCallback(() => setState({ status: 'failed', was: true }), []);

  useEffect(() => {
    let live = true;
    const check = async () => {
      try {
        const data = await api('/api/admin/me');
        if (live) setState({ status: 'ok', secondsLeft: data?.seconds_left });
      } catch (err) {
        if (!live) return;
        if (err instanceof ApiError && err.status === 401) over();
        else setState({ status: 'failed' });
      }
    };
    const onPageShow = (event) => {
      if (event.persisted) {
        setState({ status: 'checking' });
        check();
      }
    };
    check();
    window.addEventListener('pageshow', onPageShow);
    return () => {
      live = false;
      window.removeEventListener('pageshow', onPageShow);
    };
  }, [over]);

  useCloseReport(state.status !== 'over', over);
  useSignInRetry(state.status === 'failed', over);

  if (state.status === 'ok') {
    return (
      <AdminIdle secondsLeft={state.secondsLeft} onOver={over} onFailed={failed}>
        {children}
      </AdminIdle>
    );
  }
  if (state.status === 'failed') {
    return (
      <main id="main" className="admin-main">
        <Notice focusKey={state.was ? 1 : undefined} />
      </main>
    );
  }
  return null;
}
