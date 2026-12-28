import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { Provider } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { vi } from 'vitest';
import { routes } from './app.routes';
import { ChatStore } from './features/chat/chat.store';

// The first load of the icon library takes several seconds under the test runner.
const SLOW = 30_000;

const ORBIT = {
  id: 'Q5',
  name: 'Orbit',
  year: 2015,
  kind: 'movie',
  genres: ['drama'],
  stars: null,
  verdict: null,
  in_watchlist: false,
  poster: null,
};

function setUp(...extra: Provider[]): HttpTestingController {
  TestBed.configureTestingModule({
    providers: [provideRouter(routes), provideHttpClient(), provideHttpClientTesting(), ...extra],
  });
  return TestBed.inject(HttpTestingController);
}

/** Opens an address with an account already in use. */
async function open(url: string, last = { reply: 'Hello!', options: [] as string[], cards: [] }) {
  const http = setUp();
  const harness = await RouterTestingHarness.create();
  const arriving = harness.navigateByUrl(url);
  const session = await vi.waitFor(() => http.expectOne('/api/session'));
  session.flush({ id: '1', name: 'Rita', last });
  await arriving;
  return { http, harness };
}

describe('web app', () => {
  it(
    'asks for an account first',
    async () => {
      const http = setUp();
      const harness = await RouterTestingHarness.create();
      const arriving = harness.navigateByUrl('/');
      const request = await vi.waitFor(() => http.expectOne('/api/session'));
      request.flush({}, { status: 401, statusText: 'Unauthorized' });
      await arriving;

      expect(harness.routeNativeElement?.textContent).toContain('Who is watching?');
    },
    SLOW,
  );

  it(
    'shows the last reply with its options',
    async () => {
      const { harness } = await open('/chat', {
        reply: 'Hello!',
        options: ['My watchlist'],
        cards: [],
      });
      await harness.fixture.whenStable();

      expect(harness.routeNativeElement?.textContent).toContain('My watchlist');
    },
    SLOW,
  );

  it('sends one message at a time and draws cards in place of the list', () => {
    const http = setUp(ChatStore);
    const chat = TestBed.inject(ChatStore);
    chat.start('1', null);

    chat.send('a thriller');
    chat.send('a thriller');
    http.expectOne('/api/chat/messages').flush({
      reply: 'Here:\n1. Orbit (2015)\nPick one.',
      options: ['Something else'],
      cards: [{ ...ORBIT, reason: 'tense' }],
    });

    expect(chat.messages().map((m) => m.text)).toEqual(['a thriller', 'Here:']);
    expect(chat.messages()[1].cards?.[0].name).toBe('Orbit');
    expect(chat.options()).toEqual(['Something else']);
  });

  it(
    'says when the home pick is not personal',
    async () => {
      const { http, harness } = await open('/');
      (await vi.waitFor(() => http.expectOne('/api/home'))).flush({
        personal: false,
        reviews: 0,
        pick: { ...ORBIT, reason: null },
        rows: [{ title: 'Popular movies', items: [ORBIT] }],
      });
      await harness.fixture.whenStable();

      const text = harness.routeNativeElement?.textContent;
      expect(text).toContain('not picked for you');
      expect(text).toContain('Popular movies');
    },
    SLOW,
  );

  it(
    'saves a review with its stars',
    async () => {
      const { http, harness } = await open('/titles/Q5');
      const detail = { ...ORBIT, description: '', directors: [], cast: [], review: null };
      (await vi.waitFor(() => http.expectOne('/api/titles/Q5'))).flush(detail);
      http.expectOne('/api/titles/Q5/similar').flush([]);
      await harness.fixture.whenStable();
      const page = harness.routeNativeElement!;

      page.querySelectorAll<HTMLInputElement>('input[type=radio]')[3].click();
      await harness.fixture.whenStable();
      page.querySelector('form')!.dispatchEvent(new Event('submit'));

      const saved = http.expectOne('/api/titles/Q5/review');
      expect(saved.request.body).toEqual({ stars: 4, text: '' });
    },
    SLOW,
  );
});
