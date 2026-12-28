import {
  ChangeDetectionStrategy,
  Component,
  ElementRef,
  effect,
  inject,
  viewChild,
} from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { Title } from '@angular/platform-browser';
import { NavigationEnd, Router, RouterOutlet } from '@angular/router';
import { filter, map } from 'rxjs';
import { I18n, Key } from './core/i18n/i18n';
import { AppFooter } from './layout/app-footer/app-footer';
import { AppHeader } from './layout/app-header/app-header';
import { ToastHost } from './shared/ui/toast-host/toast-host';

const PAGES: Readonly<Record<string, Key>> = {
  '/': 'home',
  '/browse': 'browse',
  '/chat': 'chat',
  '/watchlist': 'myList',
  '/reviews': 'myReviews',
};

/** The frame every screen sits in: header, content, notices and footer. */
@Component({
  selector: 'app-root',
  imports: [RouterOutlet, AppHeader, AppFooter, ToastHost],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './app.html',
  styleUrl: './app.css',
})
export class App {
  protected readonly t = inject(I18n).t;
  private readonly content = viewChild.required<ElementRef<HTMLElement>>('content');

  constructor() {
    const title = inject(Title);
    const path = toSignal(
      inject(Router).events.pipe(
        filter((event) => event instanceof NavigationEnd),
        map((event) => event.urlAfterRedirects.split('?')[0]),
      ),
    );
    // Each screen has its own title, in the screen's language (FR-89).
    effect(() => {
      const key = PAGES[path() ?? ''];
      if (key) {
        title.setTitle(`${this.t(key)} · NextWatch`);
      }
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
