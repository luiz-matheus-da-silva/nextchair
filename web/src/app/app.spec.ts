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
    chat.start(null);

    chat.send('a thriller');
    chat.send('a thriller');
    http.expectOne('/api/chat/messages').flush({ reply: 'Here', options: ['Something else'] });

    expect(chat.messages().map((m) => m.text)).toEqual(['a thriller', 'Here']);
    expect(chat.options()).toEqual(['Something else']);
  });
});
