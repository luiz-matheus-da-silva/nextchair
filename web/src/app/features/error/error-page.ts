import { ChangeDetectionStrategy, Component, computed, inject } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { LucideRotateCw } from '@lucide/angular';
import { I18n, Key } from '../../core/i18n';

interface Problem {
  readonly title: Key;
  readonly text: Key;
}

const PROBLEMS: Record<'missing' | 'offline' | 'ai', Problem> = {
  missing: { title: 'missingTitle', text: 'missingText' },
  offline: { title: 'offlineTitle', text: 'offlineText' },
  ai: { title: 'aiTitle', text: 'aiText' },
};

/** An unknown address, a stopped API or a silent model: what happened and a way on (FR-76). */
@Component({
  selector: 'app-error-page',
  imports: [RouterLink, LucideRotateCw],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <p class="code" aria-hidden="true">4<img src="logo.svg" alt="" />4</p>
    <h1>{{ t(problem().title) }}</h1>
    <p class="text">{{ t(problem().text) }}</p>
    <div class="actions">
      @if (why() === 'missing') {
        <a class="primary" routerLink="/">{{ t('goHome') }}</a>
      } @else {
        <button type="button" (click)="retry()">
          <svg lucideRotateCw [size]="18"></svg> {{ t('tryAgain') }}
        </button>
      }
      @if (why() !== 'offline') {
        <a class="secondary" routerLink="/browse">{{ t('browseTitles') }}</a>
      }
    </div>
  `,
  styles: `
    :host {
      display: flex;
      flex: 1;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      padding: 32px 0 48px;
      text-align: center;
      animation: arrive 180ms ease-out;
    }
    /* The logo stands for the zero. */
    .code {
      display: flex;
      align-items: center;
      gap: 0.08em;
      margin: 0;
      font-size: clamp(6rem, 28vw, 13rem);
      font-weight: 700;
      line-height: 1;
      letter-spacing: -0.02em;
    }
    .code img {
      width: 0.82em;
      height: 0.8em;
    }
    h1 {
      margin: 24px 0 8px;
      text-wrap: balance;
    }
    .text {
      max-width: 44ch;
      margin: 0;
      color: var(--ink-muted);
      text-wrap: pretty;
    }
    .actions {
      display: flex;
      flex-wrap: wrap;
      justify-content: center;
      gap: 12px;
      margin-top: 24px;
    }
    a {
      display: inline-flex;
      align-items: center;
      min-height: 44px;
      padding: 0 20px;
      border: 1px solid var(--line-strong);
      border-radius: var(--radius-control);
      color: var(--ink);
      font-weight: 600;
      text-decoration: none;
    }
    a:hover {
      border-color: var(--accent);
    }
    a.primary {
      border-color: var(--accent);
      background: var(--accent);
      color: var(--accent-ink);
    }
  `,
})
export class ErrorPage {
  protected readonly t = inject(I18n).t;
  private readonly router = inject(Router);
  private readonly params = toSignal(inject(ActivatedRoute).queryParamMap, { requireSync: true });
  protected readonly why = computed(() => {
    const why = this.params().get('why');
    return why === 'offline' || why === 'ai' ? why : 'missing';
  });
  protected readonly problem = computed(() => PROBLEMS[this.why()]);

  protected retry(): void {
    // Only an address inside this application is followed.
    void this.router.navigateByUrl(this.params().get('from') || '/');
  }
}
