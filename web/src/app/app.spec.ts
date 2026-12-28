import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { Provider } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { vi } from 'vitest';
import { routes } from './app.routes';
import { ChatStore } from './features/chat/chat.store';

function setUp(...extra: Provider[]): HttpTestingController {
  TestBed.configureTestingModule({
    providers: [provideRouter(routes), provideHttpClient(), provideHttpClientTesting(), ...extra],
  });
  return TestBed.inject(HttpTestingController);
}

// The first load of the icon library takes several seconds under the test runner.
const SLOW = 30_000;

describe('web chat', () => {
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
      const http = setUp();
      const harness = await RouterTestingHarness.create();
      const arriving = harness.navigateByUrl('/');
      const request = await vi.waitFor(() => http.expectOne('/api/session'));
      request.flush({
        id: '1',
        name: 'Rita',
        last: { reply: 'Hello!', options: ['My watchlist'] },
      });
      await arriving;
      await harness.fixture.whenStable();

      expect(harness.routeNativeElement?.textContent).toContain('My watchlist');
    },
    SLOW,
  );

  it('sends one message at a time and takes the options from the server', () => {
    const http = setUp(ChatStore);
    const chat = TestBed.inject(ChatStore);
    chat.start('1', null);

    chat.send('a thriller');
    chat.send('a thriller');
    http.expectOne('/api/chat/messages').flush({ reply: 'Here', options: ['Something else'] });

    expect(chat.messages().map((m) => m.text)).toEqual(['a thriller', 'Here']);
    expect(chat.options()).toEqual(['Something else']);
  });

  it(
    'says when the suggestions are not personal',
    async () => {
      const http = setUp();
      const harness = await RouterTestingHarness.create();
      const arriving = harness.navigateByUrl('/for-you');
      const session = await vi.waitFor(() => http.expectOne('/api/session'));
      session.flush({ id: '1', name: 'Rita', last: { reply: 'Hello!', options: [] } });
      await arriving;
      const request = await vi.waitFor(() => http.expectOne('/api/recommendations'));
      request.flush({ personal: false, reviews: 0, items: [] });
      await harness.fixture.whenStable();

      expect(harness.routeNativeElement?.textContent).toContain('not picked for you');
    },
    SLOW,
  );

  it(
    'saves a review with its stars',
    async () => {
      const http = setUp();
      const harness = await RouterTestingHarness.create();
      const arriving = harness.navigateByUrl('/titles/Q5');
      const session = await vi.waitFor(() => http.expectOne('/api/session'));
      session.flush({ id: '1', name: 'Rita', last: { reply: 'Hello!', options: [] } });
      await arriving;
      const title = {
        id: 'Q5',
        name: 'Orbit',
        year: 2015,
        kind: 'movie',
        genres: ['drama'],
        stars: null,
        verdict: null,
        in_watchlist: false,
        description: '',
        directors: [],
        cast: [],
        review: null,
      };
      (await vi.waitFor(() => http.expectOne('/api/titles/Q5'))).flush(title);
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
