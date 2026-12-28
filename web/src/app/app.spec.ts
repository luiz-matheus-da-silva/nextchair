import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { routes } from './app.routes';

describe('chat screen', () => {
  beforeEach(() => TestBed.configureTestingModule({ providers: [provideRouter(routes)] }));

  it('greets the customer and does not pretend it can send', async () => {
    const harness = await RouterTestingHarness.create('/');
    const page = harness.routeNativeElement!;

    expect(page.querySelector('[role="log"]')?.textContent).toContain('opening hours');
    expect(page.querySelector('button')?.disabled).toBe(true);
  });
});
