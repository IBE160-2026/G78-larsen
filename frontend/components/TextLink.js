// Text link (UX-DR6): always underlined, never colour alone. Site paths use Next's client navigation, so the
// FocusMover runs; other origins are plain links (following one is the Guest's choice, not a page request).
// `onClick` runs before the navigation (Review's Book seats link starts a new draft with it). `replace` makes a site
// link replace the history entry instead of adding one (the Administrator pages keep one entry, AD-27); guest links
// leave it out and add an entry as usual.
import Link from 'next/link';

export default function TextLink({ href, children, onClick, replace = false }) {
  if (href.startsWith('/')) {
    return (
      <Link className="text-link" href={href} onClick={onClick} replace={replace}>
        {children}
      </Link>
    );
  }
  return (
    <a className="text-link" href={href} onClick={onClick}>
      {children}
    </a>
  );
}
