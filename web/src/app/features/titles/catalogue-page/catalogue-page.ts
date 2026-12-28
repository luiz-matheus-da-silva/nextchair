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
import { Subject, catchError, debounce, of, switchMap, tap, timer } from 'rxjs';
import {
  LucideArrowUpDown,
  LucideCalendar,
  LucideChevronDown,
  LucideFilm,
  LucideLanguages,
  LucideLayoutGrid,
  LucideLoaderCircle,
  LucideMonitorPlay,
  LucideSearch,
  LucideSearchX,
  LucideStar,
  LucideTags,
  LucideTv,
  LucideX,
} from '@lucide/angular';
import { Api, Facets, TitleFilters, TitleSummary } from '../../../core/api/api';
import { TitleCard } from '../../../shared/ui/title-card/title-card';

/** Every title, searched and filtered (FR-60). */
import { I18n } from '../../../core/i18n/i18n';
import { Toasts } from '../../../core/notices/toasts';

@Component({
  selector: 'app-catalogue-page',
  imports: [
    TitleCard,
    LucideArrowUpDown,
    LucideCalendar,
    LucideChevronDown,
    LucideFilm,
    LucideLanguages,
    LucideLayoutGrid,
    LucideLoaderCircle,
    LucideMonitorPlay,
    LucideSearch,
    LucideSearchX,
    LucideStar,
    LucideTags,
    LucideTv,
    LucideX,
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './catalogue-page.html',
  styleUrl: './catalogue-page.css',
})
export class CataloguePage {
  private readonly toasts = inject(Toasts);
  private readonly i18n = inject(I18n);
  protected readonly t = this.i18n.t;
  private readonly api = inject(Api);
  private readonly router = inject(Router);
  private readonly route = inject(ActivatedRoute);
  /** How long to wait before asking: typing sends one search, a choice goes at once. */
  private readonly changed = new Subject<number>();

  // The filters live in the address, so that going back from a title keeps them.
  protected readonly filters = signal<TitleFilters>(this.route.snapshot.queryParams);
  protected readonly facets = signal<Facets>({
    genres: [],
    decades: [],
    services: [],
    languages: [],
    posters: false,
  });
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
    this.api.facets().subscribe({
      next: (facets) => this.facets.set(facets),
      error: () => this.toasts.show('error', this.t('actionFailed')),
    });
    this.changed
      .pipe(
        debounce((wait) => timer(wait)),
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

  protected readonly languages = computed(() =>
    this.facets()
      .languages.map((value) => ({ value, label: this.i18n.languageName(value) }))
      .sort((a, b) => a.label.localeCompare(b.label, this.i18n.language())),
  );

  protected readonly scores = [8, 7, 6, 5];

  // The empty value is the default order, so it stays out of the address.
  protected readonly sorts = [
    { value: '', label: 'sortPopular' },
    { value: 'score', label: 'sortScore' },
    { value: 'newest', label: 'sortNewest' },
    { value: 'name', label: 'sortName' },
  ] as const;

  // An order hides nothing, so it alone does not count as filtering.
  protected readonly filtered = computed(() =>
    Object.entries(this.filters()).some(([name, value]) => name !== 'sort' && !!value),
  );

  protected value(event: Event): string {
    return (event.target as HTMLInputElement | HTMLSelectElement).value;
  }

  protected set(name: keyof TitleFilters, value: string): void {
    this.apply({ ...this.filters(), [name]: value || undefined }, name === 'q' ? 250 : 0);
  }

  protected clear(): void {
    this.apply({});
  }

  private apply(filters: TitleFilters, wait = 0): void {
    this.filters.set(filters);
    void this.router.navigate([], { queryParams: filters, replaceUrl: true });
    // The animation starts with the keystroke, not when the request leaves.
    this.loading.set(true);
    this.changed.next(wait);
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
