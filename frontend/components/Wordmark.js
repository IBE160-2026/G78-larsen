// Wordmark (UX-DR7): the Saunalöyly emblem in place of the typeset name. On Landing it is the page's one h1 (the
// focus target); everywhere else it is a link to Landing. The emblem is decorative: a visually hidden "Saunalöyly"
// is the heading text and the link's name, so screen readers and the page's text read the name once.
import Link from 'next/link';

// Logo option 23 (Lisa, 2026-12-02): a disc filled up to its outer ring, "SAUNALÖYLY" in Finlandica along the top
// of the band, a diamond at each end, three dots at the bottom, and three steam wisps over a bench in the middle.
// Colours come from the tokens through the classes in styles.css. The lettering is drawn as outlines, not as text,
// so the page's text holds the name once and the emblem never waits for a font.
// "SAUNALÖYLY" outlined from frontend/public/fonts/finlandica-variable.woff2 at weight 500, size 21, letter spacing 6,
// on a baseline arc of radius 111 around (150, 150), centred at the top (generated once with fontTools).
const LETTERING =
  'M75.68 67.84Q74.71 68.71 73.64 69.18Q72.57 69.65 71.47 69.75L70.74 67.81Q71.74 67.71 72.6 67.35Q73.46 66.98 74.2 66.32Q75.16 65.45 75.25 64.52Q75.34 63.59 74.63 62.8Q74.03 62.14 73.24 62Q72.44 61.86 71.51 62.52L70.76 63.06Q69.81 63.73 68.84 63.96Q67.86 64.18 66.94 63.87Q66.01 63.57 65.21 62.68Q64.36 61.74 64.15 60.63Q63.94 59.51 64.4 58.36Q64.86 57.21 66.05 56.14Q66.87 55.4 67.8 54.95Q68.74 54.51 69.65 54.38L70.4 56.22Q69.52 56.37 68.8 56.75Q68.07 57.14 67.49 57.66Q66.46 58.59 66.34 59.49Q66.22 60.39 66.81 61.05Q67.42 61.73 68.12 61.74Q68.81 61.75 69.52 61.24L70.29 60.69Q71.9 59.53 73.46 59.68Q75.01 59.84 76.23 61.19Q77.16 62.22 77.42 63.37Q77.68 64.52 77.25 65.66Q76.82 66.81 75.68 67.84Z M84.93 59.9 80.21 45.44 83.01 43.62 94.32 53.8 92.31 55.11 83.68 47.1 82.89 46.19Q82.79 46.07 82.68 46.15Q82.57 46.22 82.63 46.36L83.14 47.46L86.94 58.6ZM85.28 55.24 84.62 53.26 88.38 50.83 89.92 52.23ZM79.35 48.39 78.26 46.71 80.6 45.19 81.55 46.96Z M105.89 48.37Q104.59 48.93 103.37 48.84Q102.15 48.75 101.18 48.04Q100.22 47.33 99.68 46.1L95.56 36.6L97.76 35.65L101.88 45.17Q102.3 46.15 103.17 46.5Q104.05 46.84 105.04 46.41Q106.02 45.99 106.37 45.11Q106.72 44.24 106.3 43.25L102.17 33.73L104.36 32.78L108.45 42.29Q108.98 43.53 108.84 44.71Q108.7 45.9 107.94 46.85Q107.19 47.81 105.89 48.37Z M119.04 43.29 115.57 29.01 117.45 28.55 125.23 37.1Q125.36 37.22 125.46 37.13Q125.56 37.05 125.5 36.92L124.87 35.44L122.87 27.23L125.07 26.7L128.54 40.99L126.5 41.48L119 33.26Q118.87 33.11 118.76 33.18Q118.65 33.26 118.71 33.42L119.32 34.87L121.23 42.76Z M136.81 39.65 139.69 24.71 143.03 24.48 147.98 38.87 145.59 39.04 141.92 27.85 141.68 26.67Q141.65 26.52 141.51 26.53Q141.38 26.54 141.36 26.69L141.28 27.89L139.2 39.48ZM139.38 35.74 139.76 33.69 144.22 33.38 144.89 35.36ZM137.51 26.87 137.37 24.87 140.16 24.68 140.13 26.69Z M156.12 39.13 157.33 24.48 159.7 24.67 158.67 37.18 163.43 37.57 163.25 39.72Z M175.95 42.33Q174.86 42.07 174.02 41.52Q173.19 40.97 172.68 40.13Q172.35 39.55 172.16 38.79Q171.97 38.03 172.05 36.82Q172.13 35.61 172.59 33.71Q173.05 31.8 173.53 30.69Q174.01 29.57 174.53 28.97Q175.05 28.37 175.6 28.03Q176.43 27.51 177.43 27.4Q178.42 27.29 179.51 27.55Q180.6 27.82 181.43 28.37Q182.27 28.92 182.77 29.76Q183.13 30.32 183.31 31.09Q183.49 31.86 183.41 33.07Q183.32 34.28 182.87 36.18Q182.41 38.09 181.93 39.2Q181.45 40.32 180.94 40.91Q180.43 41.5 179.86 41.86Q179.02 42.38 178.03 42.49Q177.03 42.6 175.95 42.33ZM176.45 40.24Q177.71 40.54 178.57 40Q179.43 39.46 179.8 38.27Q180.04 37.51 180.22 36.89Q180.4 36.27 180.56 35.63Q180.71 34.97 180.84 34.33Q180.96 33.7 181.09 32.93Q181.3 31.7 180.78 30.83Q180.26 29.95 179 29.65Q177.75 29.35 176.89 29.89Q176.02 30.42 175.66 31.62Q175.42 32.36 175.24 32.99Q175.06 33.61 174.9 34.26Q174.74 34.9 174.62 35.54Q174.5 36.17 174.37 36.96Q174.15 38.19 174.67 39.06Q175.2 39.93 176.45 40.24ZM180.63 26.59 181.16 24.37 183.24 24.87 182.71 27.09ZM176.87 25.68 177.41 23.46 179.49 23.97 178.95 26.18Z M191.64 47.1 194.07 41.27 193.6 31.99 195.94 32.96 196.11 38.35 195.9 39.52Q195.88 39.66 195.99 39.71Q196.1 39.76 196.19 39.64L196.88 38.67L200.83 35L203.14 35.97L196.23 42.17L193.8 48Z M204.32 53.15 211.85 40.53 213.9 41.75 207.46 52.53 211.56 54.97 210.46 56.82Z M218.99 63.03 222.96 58.13 225.14 49.1 227.1 50.69 225.75 55.9 225.21 56.97Q225.16 57.1 225.25 57.18Q225.34 57.25 225.46 57.17L226.4 56.43L231.22 54.02L233.17 55.61L224.78 59.61L220.81 64.51Z';

function Emblem() {
  return (
    <svg className="wordmark-logo" viewBox="14 14 272 272" aria-hidden="true" focusable="false">
      <circle className="wordmark-logo-disc" cx="150" cy="150" r="134" strokeWidth="2" />
      <circle className="wordmark-logo-line" cx="150" cy="150" r="100" strokeWidth="1.75" />
      {/* "SAUNALÖYLY" as outlines of Finlandica 500 along the band's top arc (LETTERING, above) */}
      <path className="wordmark-logo-fill" d={LETTERING} />
      <g className="wordmark-logo-fill">
        <path d="M30 150 L34 146 L38 150 L34 154 Z" />
        <path d="M262 150 L266 146 L270 150 L266 154 Z" />
        <circle cx="126" cy="265" r="1.6" />
        <circle cx="150" cy="267" r="2.4" />
        <circle cx="174" cy="265" r="1.6" />
        <circle cx="150" cy="225" r="2.5" />
      </g>
      <g className="wordmark-logo-line" strokeWidth="3" strokeLinecap="round">
        <path d="M128 190 C116 172 140 160 128 142 S116 116 128 104" />
        <path d="M150 196 C137 176 163 162 150 140 S137 108 150 92" />
        <path d="M172 190 C160 172 184 160 172 142 S160 116 172 104" />
        <path d="M112 210 H188" strokeWidth="2" />
      </g>
    </svg>
  );
}

export default function Wordmark({ heading = false }) {
  const content = (
    <>
      <Emblem />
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
