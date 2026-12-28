import { ChangeDetectionStrategy, Component, computed, inject } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { LucideRotateCw } from '@lucide/angular';
import { I18n, Key } from '../../../core/i18n/i18n';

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
  styleUrl: './error-page.css',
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
