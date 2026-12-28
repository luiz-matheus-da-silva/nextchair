import { HttpClient, provideHttpClient, withInterceptors } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { vi } from 'vitest';
import { retryPassing } from './retry';

describe('retryPassing', () => {
  afterEach(() => vi.useRealTimers());

  function setUp() {
    vi.useFakeTimers();
    TestBed.configureTestingModule({
      providers: [provideHttpClient(withInterceptors([retryPassing])), provideHttpClientTesting()],
    });
    return [TestBed.inject(HttpClient), TestBed.inject(HttpTestingController)] as const;
  }

  const down = { status: 503, statusText: 'Down' };

  it('tries a read three times and then reports it', async () => {
    const [http, server] = setUp();
    let failed = 0;
    http.get('/x').subscribe({ error: (e) => (failed = e.status) });

    server.expectOne('/x').flush(null, down);
    await vi.advanceTimersByTimeAsync(400);
    server.expectOne('/x').flush(null, down);
    await vi.advanceTimersByTimeAsync(800);
    server.expectOne('/x').flush(null, down);

    expect(failed).toBe(503);
  });

  it('sends a POST once, and does not repeat a refusal', async () => {
    const [http, server] = setUp();
    http.post('/p', {}).subscribe({ error: () => undefined });
    http.get('/g').subscribe({ error: () => undefined });

    server.expectOne('/p').flush(null, down);
    server.expectOne('/g').flush(null, { status: 404, statusText: 'No' });
    await vi.advanceTimersByTimeAsync(2000);

    server.verify();
  });
});
