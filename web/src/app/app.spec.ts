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

describe('web chat', () => {
  it('asks for an account first', async () => {
    const http = setUp();
    const harness = await RouterTestingHarness.create();
    const arriving = harness.navigateByUrl('/');
    const request = await vi.waitFor(() => http.expectOne('/api/session'));
    request.flush({}, { status: 401, statusText: 'Unauthorized' });
    await arriving;

    expect(harness.routeNativeElement?.textContent).toContain('Who is booking?');
    // The first load of the icon library takes several seconds under the test runner.
  }, 30_000);

  it('shows what was left waiting', async () => {
    const http = setUp();
    const harness = await RouterTestingHarness.create();
    const arriving = harness.navigateByUrl('/');
    const request = await vi.waitFor(() => http.expectOne('/api/session'));
    request.flush({ id: '1', name: 'Ana', pending: 'Book it? (yes/no)' });
    await arriving;
    await harness.fixture.whenStable();

    expect(harness.routeNativeElement?.textContent).toContain('Book it?');
  });

  it('sends one message at a time', () => {
    const http = setUp(ChatStore);
    const chat = TestBed.inject(ChatStore);
    chat.start(null);

    chat.send('yes');
    chat.send('yes');
    http.expectOne('/api/chat/messages').flush({ reply: 'Booked.' });

    expect(chat.messages().map((m) => m.text)).toEqual([expect.any(String), 'yes', 'Booked.']);
    expect(chat.busy()).toBe(false);
  });

  it('offers buttons only while a yes or no is expected', () => {
    const http = setUp(ChatStore);
    const chat = TestBed.inject(ChatStore);
    chat.start(null);
    expect(chat.asksYesOrNo()).toBe(false);

    chat.send('haircut');
    http.expectOne('/api/chat/messages').flush({ reply: 'Book it? (yes/no)' });
    expect(chat.asksYesOrNo()).toBe(true);

    chat.send('yes');
    expect(chat.asksYesOrNo()).toBe(false);
  });

  it('offers first steps at the start and after a welcome', () => {
    const http = setUp(ChatStore);
    const chat = TestBed.inject(ChatStore);
    chat.start(null);
    expect(chat.offersStarters()).toBe(true);

    chat.send('haircut');
    http.expectOne('/api/chat/messages').flush({ reply: 'Which day would you like?' });
    expect(chat.offersStarters()).toBe(false);

    chat.send('oi');
    http.expectOne('/api/chat/messages').flush({ reply: 'Hello! I can help you: ...' });
    expect(chat.offersStarters()).toBe(true);
  });
});
