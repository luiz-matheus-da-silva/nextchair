import { ChangeDetectionStrategy, Component, computed, input, linkedSignal } from '@angular/core';
import { LucideFilm, LucideTv } from '@lucide/angular';
import { TitleSummary } from '../../core/api';

const TONES = 5;

/** The poster, or where fanart.tv has none, a drawn cover with the name on it. */
@Component({
  selector: 'app-poster',
  imports: [LucideFilm, LucideTv],
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { '[attr.data-tone]': 'tone()', '[class.large]': 'large()' },
  template: `
    @if (source(); as src) {
      <img [src]="src" [alt]="alt()" width="342" height="513" loading="lazy" (error)="failed()" />
    } @else {
      @if (title().kind === 'movie') {
        <svg lucideFilm class="mark" [strokeWidth]="1"></svg>
      } @else {
        <svg lucideTv class="mark" [strokeWidth]="1"></svg>
      }
      <span class="name">{{ title().name }}</span>
    }
  `,
  styles: `
    :host {
      --tone: #5a4522;
      position: relative;
      display: flex;
      align-items: flex-end;
      width: 100%;
      height: 100%;
      overflow: hidden;
      background: linear-gradient(160deg, var(--tone), var(--surface) 75%);
    }
    :host([data-tone='1']) {
      --tone: #1f4a4a;
    }
    :host([data-tone='2']) {
      --tone: #5c2f24;
    }
    :host([data-tone='3']) {
      --tone: #24405c;
    }
    :host([data-tone='4']) {
      --tone: #3f4a26;
    }
    img {
      width: 100%;
      height: 100%;
      object-fit: cover;
    }
    .mark {
      position: absolute;
      top: 22%;
      left: 50%;
      width: 48%;
      height: auto;
      transform: translateX(-50%);
      color: var(--ink);
      opacity: 0.18;
    }
    .name {
      position: relative;
      padding: 12px;
      color: var(--ink);
      font-size: 1.125rem;
      font-weight: 700;
      line-height: 1.2;
      overflow-wrap: anywhere;
    }
    :host(.large) .name {
      padding: 20px;
      font-size: 1.75rem;
    }
  `,
})
export class Poster {
  readonly title = input.required<TitleSummary>();
  /** Empty where the name is written beside the picture. */
  readonly alt = input('');
  readonly large = input(false);
  private readonly attempt = linkedSignal({
    source: () => this.title().poster,
    computation: () => 0,
  });

  /** The small preview first, the full image if that fails, then the drawn cover. */
  protected readonly source = computed(() => {
    const full = this.title().poster;
    const sources = full ? [this.large() ? full : full.replace('/fanart/', '/preview/'), full] : [];
    return sources[this.attempt()] ?? null;
  });

  protected failed(): void {
    this.attempt.update((n) => n + 1);
  }

  // The same genre keeps the same colour from one screen to the next.
  protected readonly tone = computed(() => {
    const genre = this.title().genres[0] ?? '';
    return [...genre].reduce((sum, letter) => sum + letter.charCodeAt(0), 0) % TONES;
  });
}
