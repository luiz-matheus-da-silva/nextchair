import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { ActivatedRoute, Router } from '@angular/router';
import { Subject, catchError, debounceTime, of, switchMap, tap } from 'rxjs';
import { Api, Facets, TitleFilters, TitleSummary } from '../../core/api';
import { TitleCard } from '../../shared/ui/title-card';

/** Every title, searched and filtered (FR-60). */
@Component({
  selector: 'app-catalogue-page',
  imports: [TitleCard],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <h1>Browse</h1>
    <div class="filters">
      <label>
        Name
        <input
          type="search"
          maxlength="80"
          [value]="filters().q ?? ''"
          (input)="set('q', $event)"
        />
      </label>
      <label>
        Type
        <select (change)="set('kind', $event)">
          <option value="">Any</option>
          <option value="movie" [selected]="filters().kind === 'movie'">Movies</option>
          <option value="series" [selected]="filters().kind === 'series'">Series</option>
        </select>
      </label>
      <label>
        Genre
        <select (change)="set('genre', $event)">
          <option value="">Any</option>
          @for (genre of facets().genres; track genre) {
            <option [value]="genre" [selected]="filters().genre === genre">{{ genre }}</option>
          }
        </select>
      </label>
      <label>
        Decade
        <select (change)="set('decade', $event)">
          <option value="">Any</option>
          @for (decade of facets().decades; track decade) {
            <option [value]="decade" [selected]="filters().decade === '' + decade">
              {{ decade }}s
            </option>
          }
        </select>
      </label>
    </div>

    <p class="hint" role="status">{{ status() }}</p>
    <div class="grid">
      @if (loading() && !items().length) {
        @for (n of [1, 2, 3, 4, 5, 6]; track n) {
          <div class="skeleton poster"></div>
        }
      }
      @for (title of items(); track title.id) {
        <app-title-card [title]="title" />
      }
    </div>
    @if (failed()) {
      <button type="button" class="quiet more" (click)="reload()">Try again</button>
    } @else if (cursor()) {
      <button type="button" class="quiet more" [disabled]="loading()" (click)="more()">
        Show more
      </button>
    }
  `,
  styles: `
    :host {
      display: block;
      padding-bottom: 24px;
    }
    /* The filters stay in reach while the grid scrolls under them. */
    .filters {
      position: sticky;
      top: 0;
      z-index: 1;
      padding: 8px 0;
      background: var(--paper);
      display: grid;
      grid-template-columns: 2fr 1fr 1fr 1fr;
      gap: 8px;
    }
    .filters input,
    .filters select {
      display: block;
      width: 100%;
      margin-top: 4px;
    }
    .more {
      display: flex;
      margin: 16px auto 0;
    }
    @media (max-width: 600px) {
      .filters {
        grid-template-columns: 1fr 1fr;
      }
    }
  `,
})
export class CataloguePage {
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
  protected readonly status = signal('Loading');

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
    this.reload();
  }

  protected set(name: keyof TitleFilters, event: Event): void {
    const value = (event.target as HTMLInputElement | HTMLSelectElement).value;
    this.filters.update((filters) => ({ ...filters, [name]: value || undefined }));
    void this.router.navigate([], { queryParams: this.filters(), replaceUrl: true });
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
        this.status.set(
          page.total ? `${page.total} titles` : 'No title matches. Try fewer filters.',
        );
      }),
      catchError(() => {
        this.loading.set(false);
        this.failed.set(true);
        this.status.set('The titles could not be loaded.');
        return of(null);
      }),
    );
  }
}
