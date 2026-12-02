// Wordmark (UX-DR7): the line logo over "Saunalöyly" as typeset text (logo option 40). On Landing it is the page's
// one h1 (the focus target); everywhere else it is a link to Landing. The logo is decorative: the name is the
// heading text and the link's name.
import Link from 'next/link';

// Logo option 40 (Lisa, 2026-12-02): two thin rings and a bench in the link blue, three steam wisps in the button
// blue, no fill; the colours come from the .wordmark-logo and .wordmark-steam rules in styles.css.
function Logo() {
  return (
    <svg className="wordmark-logo" viewBox="18 18 264 264" aria-hidden="true" focusable="false">
      <circle cx="150" cy="150" r="130" strokeWidth="2.5" />
      <circle cx="150" cy="150" r="122" strokeWidth="1" />
      <g strokeWidth="3.5" strokeLinecap="round" transform="translate(0 -6)">
        <g className="wordmark-steam">
          <path d="M115 200 C100 180 130 165 115 145 S100 115 115 95" />
          <path d="M150 205 C135 182 165 165 150 140 S135 105 150 78" />
          <path d="M185 200 C170 180 200 165 185 145 S170 115 185 95" />
        </g>
        <path d="M95 222 H205" />
        <path d="M112 234 H188" strokeWidth="2" />
      </g>
    </svg>
  );
}

export default function Wordmark({ heading = false }) {
  const content = (
    <>
      <Logo />
      <span className="wordmark-name">Saunalöyly</span>
    </>
  );
  if (heading) {
    return (
      <h1 className="wordmark" tabIndex={-1}>
        {content}
      </h1>
    );
  }
  return (
    <Link className="wordmark" href="/">
      {content}
    </Link>
  );
}
