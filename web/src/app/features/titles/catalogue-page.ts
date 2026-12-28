import {
  ChangeDetectionStrategy,
  Component,
  computed,
  effect,
  inject,
  signal,
  untracked,
} from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { ActivatedRoute, Router } from '@angular/router';
import { Subject, catchError, debounceTime, of, switchMap, tap } from 'rxjs';
import {
  LucideCalendar,
  LucideChevronDown,
  LucideFilm,
  LucideLayoutGrid,
  LucideLoaderCircle,
  LucideSearch,
  LucideSearchX,
  LucideTags,
  LucideTv,
  LucideX,
} from '@lucide/angular';
import { Api, Facets, TitleFilters, TitleSummary } from '../../core/api';
import { TitleCard } from '../../shared/ui/title-card';

/** Every title, searched and filtered (FR-60). */
import { I18n } from '../../core/i18n';

@Component({
  selector: 'app-catalogue-page',
  imports: [
    TitleCard,
    LucideCalendar,
    LucideChevronDown,
    LucideFilm,
    LucideLayoutGrid,
    LucideLoaderCircle,
    LucideSearch,
    LucideSearchX,
    LucideTags,
    LucideTv,
    LucideX,
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <h1>{{ t('browse') }}</h1>
    <div class="toolbar">
      <div class="search" [class.busy]="loading()">
        @if (loading()) {
          <svg lucideLoaderCircle class="icon spin" [size]="20"></svg>
        } @else {
          <svg lucideSearch class="icon" [size]="20"></svg>
        }
        <input
          type="search"
          maxlength="80"
          [attr.aria-label]="t('search')"
          [placeholder]="t('search')"
          [value]="filters().q ?? ''"
          (input)="set('q', value($event))"
        />
        @if (filters().q) {
          <button
            type="button"
            class="clear"
            [attr.aria-label]="t('clearSearch')"
            (click)="set('q', '')"
          >
            <svg lucideX [size]="18"></svg>
          </button>
        }
        <i class="progress" aria-hidden="true"></i>
      </div>

      <div class="segmented" role="group" [attr.aria-label]="t('type')">
        @for (kind of kinds; track kind.value) {
          <button
            type="button"
            [attr.aria-pressed]="(filters().kind ?? '') === kind.value"
            (click)="set('kind', kind.value)"
          >
            @switch (kind.value) {
              @case ('movie') {
                <svg lucideFilm [size]="18"></svg>
              }
              @case ('series') {
                <svg lucideTv [size]="18"></svg>
              }
              @default {
                <svg lucideLayoutGrid [size]="18"></svg>
              }
            }
            {{ t(kind.label) }}
          </button>
        }
      </div>

      <label class="choice">
        <span class="visually-hidden">{{ t('genre') }}</span>
        <svg lucideTags [size]="18"></svg>
        <select (change)="set('genre', value($event))">
          <option value="">{{ t('allGenres') }}</option>
          @for (genre of genres(); track genre.value) {
            <option [value]="genre.value" [selected]="filters().genre === genre.value">
              {{ genre.label }}
            </option>
          }
        </select>
      </label>

      <label class="choice">
        <span class="visually-hidden">{{ t('decade') }}</span>
        <svg lucideCalendar [size]="18"></svg>
        <select (change)="set('decade', value($event))">
          <option value="">{{ t('allDecades') }}</option>
          @for (decade of facets().decades; track decade) {
            <option [value]="decade" [selected]="filters().decade === '' + decade">
              {{ decade }}s
            </option>
          }
        </select>
      </label>
    </div>

    <div class="summary">
      <p class="hint" role="status">{{ status() }}</p>
      @if (filtered()) {
        <button type="button" class="link" (click)="clear()">{{ t('clearFilters') }}</button>
      }
    </div>

    <div class="grid" [class.stale]="loading() && items().length">
      @if (loading() && !items().length) {
        @for (n of [1, 2, 3, 4, 5, 6]; track n) {
          <div class="skeleton poster"></div>
        }
      }
      @for (title of items(); track title.id) {
        <app-title-card [title]="title" class="enter" [style.--i]="$index % 24" />
      }
    </div>
    @if (!loading() && !failed() && !items().length) {
      <div class="empty"><svg lucideSearchX [size]="48" [strokeWidth]="1.5"></svg></div>
    }
    @if (failed()) {
      <button type="button" class="quiet more" (click)="reload()">{{ t('tryAgain') }}</button>
    } @else if (cursor()) {
      <button type="button" class="quiet more" [disabled]="loading()" (click)="more()">
        @if (loading()) {
          <svg lucideLoaderCircle class="spin" [size]="18"></svg>
        } @else {
          <svg lucideChevronDown [size]="18"></svg>
        }
        {{ t('showMore') }}
      </button>
    }
  `,
  styles: `
    :host {
      display: block;
      padding-bottom: 24px;
    }
    /* The filters stay in reach while the grid scrolls under them. */
    .toolbar {
      position: sticky;
      top: var(--bar);
      z-index: 2;
      display: grid;
      grid-template-columns: minmax(200px, 1fr) auto 190px 170px;
      gap: 8px;
      padding: 8px 0;
      background: var(--paper);
    }
    .search {
      position: relative;
      display: flex;
      overflow: hidden;
      border-radius: var(--radius-control);
    }
    .search input {
      width: 100%;
      padding: 0 44px 0 40px;
    }
    .search input::-webkit-search-cancel-button {
      display: none;
    }
    .icon {
      position: absolute;
      top: 12px;
      left: 12px;
      color: var(--ink-muted);
      pointer-events: none;
    }
    .busy .icon {
      color: var(--accent);
    }
    .clear {
      position: absolute;
      top: 0;
      right: 0;
      width: 44px;
      padding: 0;
      border-color: transparent;
      background: transparent;
      color: var(--ink-muted);
    }
    .clear:hover:enabled {
      background: transparent;
      color: var(--ink);
    }
    /* A light running along the field while the search is out. */
    .progress {
      position: absolute;
      bottom: 0;
      left: 0;
      width: 40%;
      height: 2px;
      background: var(--accent);
      opacity: 0;
    }
    .busy .progress {
      opacity: 1;
      animation: sweep 900ms ease-in-out infinite;
    }
    @keyframes sweep {
      from {
        transform: translateX(-100%);
      }
      to {
        transform: translateX(250%);
      }
    }
    .segmented {
      display: flex;
      padding: 2px;
      gap: 2px;
      border: 1px solid var(--line-strong);
      border-radius: var(--radius-control);
      background: var(--surface);
    }
    .segmented button {
      flex: 1;
      min-height: 40px;
      padding: 0 12px;
      border: 0;
      background: transparent;
      color: var(--ink-muted);
    }
    .segmented button:hover:enabled {
      background: var(--line);
      color: var(--ink);
    }
    .segmented button[aria-pressed='true'] {
      background: var(--accent);
      color: var(--accent-ink);
    }
    .choice {
      position: relative;
      margin: 0;
    }
    .choice svg {
      position: absolute;
      top: 13px;
      left: 12px;
      color: var(--ink-muted);
      pointer-events: none;
    }
    .choice select {
      width: 100%;
      padding-left: 38px;
    }
    .summary {
      display: flex;
      align-items: center;
      justify-content: space-between;
      min-height: 44px;
    }
    .summary p {
      margin: 0;
    }
    .link {
      padding: 0 8px;
      border-color: transparent;
      background: transparent;
      color: var(--accent);
    }
    .link:hover:enabled {
      background: transparent;
      text-decoration: underline;
    }
    .grid {
      transition: opacity 150ms ease-out;
    }
    /* Old results dim until the new ones arrive. */
    .grid.stale {
      opacity: 0.45;
    }
    .empty {
      display: flex;
      justify-content: center;
      padding: 48px 0;
      color: var(--line-strong);
    }
    .more {
      display: flex;
      margin: 16px auto 0;
    }
    @media (max-width: 800px) {
      .toolbar {
        position: static;
        grid-template-columns: 1fr 1fr;
      }
      .search,
      .segmented {
        grid-column: 1 / -1;
      }
    }
  `,
})
export class CataloguePage {
  private readonly i18n = inject(I18n);
  protected readonly t = this.i18n.t;
  private readonly api = inject(Api);
  private readonly router = inject(Router);
  private readonly route = inject(ActivatedRoute);
  private readonly changed = new Subject<void>();

  // The filters live in the address, so that going back from a title keeps them.
  protected readonly filters = signal<TitleFilters>(this.route.snapshot.queryParams);
  protected readonly facets = signal<Facets>({ genres: [], decades: [], posters: false });
  protected readonly items = signal<readonly TitleSummary[]>([]);
  protected readonly cursor = signal<string | null>(null);
  protected readonly loading = signal(true);
  protected readonly failed = signal(false);
  private readonly total = signal(0);
  protected readonly status = computed(() => {
    if (this.failed()) return this.t('titlesFailed');
    if (this.loading() && !this.items().length) return this.t('loading');
    return this.total() ? this.t('titleCount', { n: this.total() }) : this.t('noMatch');
  });

  constructor() {
    this.api.facets().subscribe((facets) => this.facets.set(facets));
    this.changed
      .pipe(
        debounceTime(250),
        // A slow answer to an older search must not replace a newer one.
        switchMap(() => this.load(null)),
        takeUntilDestroyed(),
      )
      .subscribe();
    effect(() => {
      this.i18n.language();
      untracked(() => this.reload());
    });
  }

  protected readonly kinds = [
    { value: '', label: 'any' },
    { value: 'movie', label: 'movies' },
    { value: 'series', label: 'seriesMany' },
  ] as const;

  /** Named and sorted in the language on screen, whatever order the codes come in. */
  protected readonly genres = computed(() =>
    this.facets()
      .genres.map((value) => ({ value, label: this.i18n.genre(value) }))
      .sort((a, b) => a.label.localeCompare(b.label, this.i18n.language())),
  );

  protected readonly filtered = computed(() => Object.values(this.filters()).some(Boolean));

  protected value(event: Event): string {
    return (event.target as HTMLInputElement | HTMLSelectElement).value;
  }

  protected set(name: keyof TitleFilters, value: string): void {
    this.apply({ ...this.filters(), [name]: value || undefined });
  }

  protected clear(): void {
    this.apply({});
  }

  private apply(filters: TitleFilters): void {
    this.filters.set(filters);
    void this.router.navigate([], { queryParams: filters, replaceUrl: true });
    // The animation starts with the keystroke, not when the request leaves.
    this.loading.set(true);
    this.changed.next();
  }

  protected reload(): void {
    this.load(null).subscribe();
  }

  protected more(): void {
    this.load(this.cursor()).subscribe();
  }

  private load(cursor: string | null) {
    this.loading.set(true);
    this.failed.set(false);
    return this.api.titles(this.filters(), cursor).pipe(
      tap((page) => {
        this.items.update((items) => (cursor ? [...items, ...page.items] : page.items));
        this.cursor.set(page.next_cursor);
        this.loading.set(false);
        this.total.set(page.total);
      }),
      catchError(() => {
        this.loading.set(false);
        this.failed.set(true);
        return of(null);
      }),
    );
  }
}
