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
import { Api, Facets, TitleFilters, TitleSummary } from '../../../core/api/api';
import { TitleCard } from '../../../shared/ui/title-card/title-card';

/** Every title, searched and filtered (FR-60). */
import { I18n } from '../../../core/i18n/i18n';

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
  templateUrl: './catalogue-page.html',
  styleUrl: './catalogue-page.css',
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
