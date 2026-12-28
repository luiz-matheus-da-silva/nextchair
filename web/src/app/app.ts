import {
  ChangeDetectionStrategy,
  Component,
  ElementRef,
  computed,
  effect,
  inject,
  signal,
  viewChild,
} from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { NavigationEnd, Router, RouterOutlet } from '@angular/router';
import { filter, map } from 'rxjs';
import { I18n, Key } from './core/i18n/i18n';
import { PageMeta } from './core/seo/page-meta';
import { ChatDock } from './features/chat/chat-dock/chat-dock';
import { AppFooter } from './layout/app-footer/app-footer';
import { AppHeader } from './layout/app-header/app-header';
import { ToastHost } from './shared/ui/toast-host/toast-host';

// The title page is absent: it describes itself once it knows which title it shows.
const PAGES: Readonly<Record<string, readonly [name: Key, description: Key]>> = {
  '/': ['home', 'metaHome'],
  '/browse': ['browse', 'metaBrowse'],
  '/chat': ['chat', 'metaChat'],
  '/watchlist': ['myList', 'metaWatchlist'],
  '/reviews': ['myReviews', 'metaReviews'],
  '/account': ['account', 'metaAccount'],
};

/** The frame every screen sits in: header, content, notices and footer. */
@Component({
  selector: 'app-root',
  imports: [RouterOutlet, AppHeader, AppFooter, ToastHost, ChatDock],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './app.html',
  styleUrl: './app.css',
})
export class App {
  protected readonly t = inject(I18n).t;
  private readonly content = viewChild.required<ElementRef<HTMLElement>>('content');

  private readonly path = toSignal(
    inject(Router).events.pipe(
      filter((event) => event instanceof NavigationEnd),
      map((event) => event.urlAfterRedirects.split('?')[0]),
    ),
  );
  /** The screens where one looks for something to watch, and may want to ask (FR-101). */
  protected readonly docked = computed(() => /^\/(browse$|titles\/)/.test(this.path() ?? ''));
  protected readonly asking = signal(false);

  constructor() {
    // The panel does not reopen by itself on coming back to these screens.
    effect(() => {
      if (!this.docked()) {
        this.asking.set(false);
      }
    });
    const meta = inject(PageMeta);
    const path = this.path;
    // Each screen has its own name and description, in the screen's language (FR-89, FR-102).
    effect(() => {
      const now = path();
      if (now === undefined || now.startsWith('/titles/')) {
        return;
      }
      const [name, description] = PAGES[now] ?? ['notFound', 'metaAccount'];
      // Only the screen reachable without an account has anything for a search engine.
      meta.set({
        name: this.t(name),
        description: this.t(description),
        path: now,
        index: now === '/account',
      });
    });
    // A new screen is announced and tabbed from its start. The first one is left alone, and so
    // is a change of filters, which keeps the person where they are.
    let last: string | undefined;
    effect(() => {
      const now = path();
      if (last !== undefined && now !== last) {
        this.content().nativeElement.focus({ preventScroll: true });
      }
      last = now;
    });
  }

  protected skip(event: Event, content: HTMLElement): void {
    // The base address would turn the fragment into a visit to the home page.
    event.preventDefault();
    content.focus();
  }
}
