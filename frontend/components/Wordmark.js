// Wordmark (UX-DR7): the steam logo above "Saunalöyly" as typeset text. On Landing it is the page's one h1 (the
// focus target); everywhere else it is a link to Landing. The logo is decorative: the name is the accessible name.
import Link from 'next/link';

// Logo option 22 (Lisa, 2026-12-02): a disc filled up to its outer ring, a thin inner ring, three steam wisps over a
// bench. Colours come from the tokens through the classes in styles.css. The lines are about twice as thick as in
// the sketch, so that they still read at 64 px.
function Logo() {
  return (
    <svg className="wordmark-logo" viewBox="18 18 264 264" aria-hidden="true" focusable="false">
      <circle className="wordmark-logo-disc" cx="150" cy="150" r="129" strokeWidth="4" />
      <circle className="wordmark-logo-line" cx="150" cy="150" r="120" strokeWidth="1.75" />
      <g className="wordmark-logo-line" strokeWidth="6" strokeLinecap="round" transform="translate(0 -6)">
        <path d="M115 200 C100 180 130 165 115 145 S100 115 115 95" />
        <path d="M150 205 C135 182 165 165 150 140 S135 105 150 78" />
        <path d="M185 200 C170 180 200 165 185 145 S170 115 185 95" />
        <path d="M95 222 H205" />
        <path d="M112 234 H188" strokeWidth="3" />
      </g>
    </svg>
  );
}

export default function Wordmark({ heading = false }) {
  if (heading) {
    return (
      <h1 className="wordmark" tabIndex={-1}>
        <Logo />
        Saunalöyly
      </h1>
    );
  }
  return (
    <Link className="wordmark" href="/">
      <Logo />
      Saunalöyly
    </Link>
  );
}
