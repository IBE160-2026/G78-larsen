// Landing (FR-1, UX-DR15, UX-DR16, UX-DR41): the Venue, how to prepare, the Saunas, where it is, and Book seats in the
// first view, with Book private sauna directly under it as an equal Booking choice (Lisa 2026-11-25, UX-DR41). The Venue facts (name, address, contact, hours, Session length, price, Saunas) come from
// `GET /api/venue` through server-api.js after `connection()`, so the page is rendered per request (AD-16, AD-17).
// Only copy is written here. If the read fails, a Notice stands where the facts would be and Book seats still works;
// no fact is shown. Below 1024 px the facts (or the Notice) are drawn in main above Before you come (FR-51). No
// Landing load creates a session (AD-8).
import { connection } from 'next/server';
import GuestShell from '@/components/GuestShell';
import BookingChoice from '@/components/BookingChoice';
import Notice from '@/components/Notice';
import RuleList from '@/components/RuleList';
import SaunaCard from '@/components/SaunaCard';
import TextLink from '@/components/TextLink';
import Wordmark from '@/components/Wordmark';
import { CHANGING_TIME, GROUP_SENTENCE, LANDING_CHOICES, SEAT_STATEMENT, VENUE_UNAVAILABLE } from '@/lib/copy';
import { getPublic } from '@/lib/server-api';
import { nok, openingHours, sessionLength } from '@/lib/venue-format';

// Landing is just "Saunalöyly" (EXPERIENCE.md, Page titles).
export const metadata = { title: { absolute: 'Saunalöyly' } };

const BOOK_SEATS = '/book-seats';
const PRIVATE_SAUNA = '/private-sauna';

// EXPERIENCE.md, Voice and Tone: Landing copy, verbatim.
const RULES = [
  {
    title: 'What to bring',
    items: [
      'Swimwear to wear at the venue.',
      'Two towels. One to sit on and one to dry yourself with.',
      'A bottle for water.',
    ],
  },
  {
    title: 'Safety',
    items: [
      'Drink enough water to avoid dehydration.',
      'Alcohol is not allowed in shared saunas.',
      'Keep rounds in the sauna to 10 minutes at most, and leave if you feel unwell.',
      'Ask the others before throwing water on the stones.',
      'Swim preferably with others, and never ice-bathe alone.',
      'Children must be supervised by an adult.',
    ],
  },
  {
    title: 'Practical',
    items: [
      CHANGING_TIME,
      'There is a wardrobe for your clothes.',
      'You can swim in the sea all year round.',
      'There are showers.',
      'There is a tap with drinking water.',
    ],
  },
];

// The lowest Private sauna price, or null when no Sauna is offered whole (Lisa, 2026-12-02).
function lowestWholePrice(saunas) {
  const prices = saunas.map((s) => s.whole_price_ore).filter(Number.isInteger);
  return prices.length ? Math.min(...prices) : null;
}

function RailFacts({ venue }) {
  const wholeFrom = lowestWholePrice(venue.saunas);
  return (
    <>
      {/* Lisa, 2026-12-02 (option A2): a label over each value, no full stops; the note under them. */}
      <dl className="rail-facts">
        <div>
          <dt>Normal opening hours</dt>
          <dd>
            Every day <span className="tabular">{openingHours(venue.opening_time, venue.closing_time)}</span>
          </dd>
        </div>
        <div>
          <dt>Sessions</dt>
          <dd>{sessionLength(venue.session_minutes)}</dd>
        </div>
        <div>
          <dt>Price</dt>
          <dd>
            {nok(venue.price_per_seat_ore)} per seat
            {wholeFrom !== null && (
              <>
                <br />
                Private sauna from {nok(wholeFrom)}
              </>
            )}
          </dd>
        </div>
      </dl>
      {/* The hours above are the normal ones; booking shows the Sessions a day really has. */}
      <p className="rail-fact rail-fact-note">Opening hours may change. Check booking for the day you{' '}want.</p>
    </>
  );
}

export default async function Landing() {
  await connection();
  const result = await getPublic('/api/venue');
  const venue = result.ok ? result.data : null;

  // The facts, or the Notice that stands in for them, are rendered twice: in the rail and in main, just above Before
  // you come. Each width shows one copy and the other is display: none, so they are shown and read once. From 1024 px
  // the rail copy shows; below it, where the layout stacks, the main copy shows, so the Booking choices come right
  // under the Wordmark (FR-51, Lisa 2026-12-02 and 2026-12-03). CSS alone cannot move them out of the rail.
  const facts = venue ? <RailFacts venue={venue} /> : <Notice>{VENUE_UNAVAILABLE}</Notice>;

  const rail = (
    <>
      <Wordmark heading />
      <div className="rail-landing-facts">{facts}</div>
      <div className="booking-choices">
        <BookingChoice href={BOOK_SEATS}>{LANDING_CHOICES.seats}</BookingChoice>
        <BookingChoice href={PRIVATE_SAUNA}>{LANDING_CHOICES.private}</BookingChoice>
      </div>
    </>
  );

  return (
    <GuestShell rail={rail} mainClass="landing">
      {/* Lisa, 2026-12-02 (option 2 B): a selling line over the hero, in the link blue. Plain text: the Wordmark stays the
          page's one h1. */}
      <p className="hero-tagline">Heat, steam and the open sea</p>
      <img
        className="hero"
        src="/images/hero-sauna-by-the-water.jpg"
        alt="A dark wooden sauna with a railing on its roof, standing in calm water, with the low sun glowing softly over the open sea and golden light on the surface."
        width={2092}
        height={936}
      />
      <p className="venue-description">
        <span lang="fi">Löyly</span> is the steam that rises when water meets the hot stones. At Saunalöyly you come to
        Finnish saunas by the sea, where you can swim all year round.
      </p>

      {/* `hidden` keeps this copy out of view and out of the accessibility tree without the stylesheet too; the
          stacked layout (max-width: 1023px) shows it with display: block. */}
      <div className="landing-facts" hidden>
        {facts}
      </div>

      <section id="before-you-come" className="before" tabIndex={-1} aria-labelledby="before-you-come-heading">
        <h2 id="before-you-come-heading" className="heading-xl">
          Before you come
        </h2>
        <div className="before-cols">
          {RULES.map((rule) => (
            <RuleList key={rule.title} title={rule.title} items={rule.items} />
          ))}
        </div>
        <img
          className="before-image"
          src="/images/before-towels.jpg"
          alt="A rolled grey towel beside a beige towel in a cork tray."
          width={1892}
          height={603}
        />
      </section>

      <section className="saunas" aria-labelledby="saunas-heading">
        <div className="saunas-intro">
          <h2 id="saunas-heading" className="heading-xl">
            The saunas
          </h2>
          <p>
            {SEAT_STATEMENT} {GROUP_SENTENCE}
          </p>
        </div>
        {venue && (
          <ul className="sauna-grid">
            {venue.saunas.map((sauna) => (
              <SaunaCard key={sauna.id} sauna={sauna} />
            ))}
          </ul>
        )}
      </section>

      <img
        className="band"
        src="/images/band-loyly-steam.jpg"
        alt="Soft clouds of warm, brown-tinted steam drifting across the frame."
        width={2092}
        height={600}
      />

      <section className="find-us" aria-labelledby="find-us-heading">
        {/* Lisa, 2026-12-02: a short greeting under the heading, in the same column. */}
        <div>
          <h2 id="find-us-heading" className="heading-lg">
            Find us
          </h2>
          <p className="find-us-greeting">See you by the sea</p>
        </div>
        {venue && (
          <p className="find-us-contact">
            {venue.address_lines.map((line, i) => (
              <span key={i}>
                {line}
                <br />
              </span>
            ))}
            {venue.phone}
            <br />
            {venue.email}
          </p>
        )}
        <p>
          <TextLink href="/terms">Terms</TextLink>
          <br />
          <TextLink href="/privacy">Privacy notice</TextLink>
        </p>
      </section>
    </GuestShell>
  );
}
