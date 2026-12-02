// Wordmark (UX-DR7): the line logo over "SAUNALÖYLY" in tracked capitals. On Landing it is the page's one h1 (the
// focus target); everywhere else it is a link to Landing. Both drawings are decorative: a visually hidden
// "Saunalöyly" is the heading text and the link's name, so screen readers and the page's text read the name once,
// as it is spelt.
import Link from 'next/link';

// "SAUNALÖYLY" outlined from frontend/public/fonts/finlandica-variable.woff2 at weight 400, 18 px, letter spacing
// 0.18em, baseline at y = 0 (generated once with fontTools). Outlines, not text, so that the capitals never reach the
// page's text or the accessible name.
const NAME = { viewBox: '0.76 -15.66 124.54 15.88', width: 125, height: 16 };
const NAME_PATH =
  'M4.41 0.18Q3.37 0.18 2.39 -0.15Q1.42 -0.49 0.76 -1.04L1.3 -2.3Q1.89 -1.78 2.7 -1.49Q3.51 -1.21 4.34 -1.21Q5.62 -1.21 6.26 -1.85Q6.91 -2.5 6.91 -3.53Q6.91 -4.39 6.44 -5.04Q5.98 -5.69 4.84 -5.81L3.98 -5.9Q2.97 -6.01 2.25 -6.43Q1.53 -6.84 1.15 -7.55Q0.77 -8.26 0.77 -9.23Q0.77 -10.26 1.28 -11.06Q1.78 -11.86 2.71 -12.32Q3.64 -12.78 4.91 -12.78Q5.71 -12.78 6.53 -12.56Q7.36 -12.35 8.08 -11.88L7.63 -10.62Q6.98 -11.07 6.28 -11.25Q5.58 -11.43 4.93 -11.43Q3.64 -11.43 2.94 -10.84Q2.25 -10.26 2.25 -9.32Q2.25 -8.37 2.77 -7.88Q3.29 -7.4 4.16 -7.31L5.02 -7.22Q6.66 -7.04 7.51 -6.07Q8.37 -5.09 8.37 -3.62Q8.37 -2.54 7.89 -1.67Q7.42 -0.81 6.53 -0.31Q5.65 0.18 4.41 0.18ZM12.83 0 16.38 -12.6H18.54L22.12 0H20.59L17.75 -10.33L17.6 -11.29Q17.59 -11.39 17.49 -11.39Q17.39 -11.39 17.37 -11.29L17.21 -10.33L14.36 0ZM14.78 -3.37 15.17 -4.7H19.78L20.18 -3.37ZM14.33 -11.29V-12.6H16.87V-11.29ZM31.19 0.18Q30.02 0.18 29.13 -0.3Q28.24 -0.77 27.75 -1.64Q27.25 -2.5 27.25 -3.62V-12.6H28.76L28.75 -3.62Q28.75 -2.54 29.42 -1.86Q30.1 -1.19 31.19 -1.19Q32.29 -1.19 32.97 -1.86Q33.64 -2.54 33.64 -3.62V-12.6H35.15L35.14 -3.62Q35.14 -2.5 34.64 -1.64Q34.15 -0.77 33.25 -0.3Q32.36 0.18 31.19 0.18ZM41.54 0V-12.6H42.77L48.04 -2.75Q48.11 -2.63 48.2 -2.67Q48.29 -2.72 48.28 -2.84L48.08 -4.05V-12.6H49.52V0H48.08L43.06 -9.31Q42.98 -9.47 42.89 -9.43Q42.79 -9.4 42.8 -9.25L42.98 -8.08V0ZM54.92 0 58.46 -12.6H60.62L64.21 0H62.68L59.83 -10.33L59.69 -11.29Q59.67 -11.39 59.57 -11.39Q59.47 -11.39 59.45 -11.29L59.29 -10.33L56.45 0ZM56.86 -3.37 57.26 -4.7H61.87L62.26 -3.37ZM56.41 -11.29V-12.6H58.95V-11.29ZM69.43 0V-12.6H70.92V-1.4H75.4V0ZM84.64 0.22Q83.66 0.22 82.9 -0.07Q82.13 -0.36 81.59 -0.92Q81.22 -1.31 80.91 -1.92Q80.6 -2.52 80.43 -3.56Q80.26 -4.61 80.26 -6.3Q80.26 -7.99 80.43 -9.04Q80.6 -10.08 80.91 -10.69Q81.22 -11.3 81.59 -11.68Q82.13 -12.24 82.9 -12.53Q83.66 -12.82 84.64 -12.82Q85.61 -12.82 86.37 -12.53Q87.14 -12.24 87.68 -11.68Q88.07 -11.3 88.37 -10.69Q88.67 -10.08 88.84 -9.04Q89.01 -7.99 89.01 -6.3Q89.01 -4.61 88.84 -3.56Q88.67 -2.52 88.37 -1.92Q88.07 -1.31 87.68 -0.92Q87.14 -0.36 86.37 -0.07Q85.61 0.22 84.64 0.22ZM84.64 -1.19Q85.97 -1.19 86.66 -1.91Q87.35 -2.63 87.43 -3.85Q87.48 -4.64 87.51 -5.19Q87.53 -5.74 87.53 -6.3Q87.53 -6.88 87.51 -7.42Q87.48 -7.97 87.43 -8.75Q87.35 -9.97 86.66 -10.69Q85.97 -11.41 84.64 -11.41Q83.3 -11.41 82.61 -10.69Q81.92 -9.97 81.85 -8.75Q81.79 -7.97 81.77 -7.42Q81.74 -6.88 81.74 -6.3Q81.74 -5.74 81.77 -5.19Q81.79 -4.64 81.85 -3.85Q81.92 -2.63 82.61 -1.91Q83.3 -1.19 84.64 -1.19ZM85.45 -13.86V-15.66H86.9V-13.86ZM82.37 -13.86V-15.66H83.83V-13.86ZM96.95 0V-5.94L93.33 -12.6H95.02L97.31 -8.01L97.54 -7.27Q97.58 -7.18 97.68 -7.18Q97.78 -7.18 97.79 -7.27L98.03 -8.01L100.31 -12.6H102.01L98.39 -5.94V0ZM106.87 0V-12.6H108.36V-1.4H112.84V0ZM120.24 0V-5.94L116.62 -12.6H118.31L120.6 -8.01L120.83 -7.27Q120.87 -7.18 120.97 -7.18Q121.07 -7.18 121.09 -7.27L121.32 -8.01L123.61 -12.6H125.3L121.68 -5.94V0Z';

// Logo option 30 (Lisa, 2026-12-02): two thin rings and three steam wisps over a bench, no fill, in the text colour
// through the .wordmark-logo rule in styles.css. The lines are about 1.5 times those of the 117 px sketch, so that
// they keep its weight at 80 px.
function Logo() {
  return (
    <svg className="wordmark-logo" viewBox="18 18 264 264" aria-hidden="true" focusable="false">
      <circle cx="150" cy="150" r="129" strokeWidth="3.75" />
      <circle cx="150" cy="150" r="121" strokeWidth="1.5" />
      <g strokeWidth="5" strokeLinecap="round" transform="translate(0 -6)">
        <path d="M115 200 C100 180 130 165 115 145 S100 115 115 95" />
        <path d="M150 205 C135 182 165 165 150 140 S135 105 150 78" />
        <path d="M185 200 C170 180 200 165 185 145 S170 115 185 95" />
        <path d="M95 222 H205" />
        <path d="M112 234 H188" strokeWidth="3" />
      </g>
    </svg>
  );
}

function Name() {
  return (
    <svg className="wordmark-name" {...NAME} aria-hidden="true" focusable="false">
      <path d={NAME_PATH} />
    </svg>
  );
}

export default function Wordmark({ heading = false }) {
  const content = (
    <>
      <Logo />
      <Name />
      <span className="visually-hidden">Saunalöyly</span>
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
