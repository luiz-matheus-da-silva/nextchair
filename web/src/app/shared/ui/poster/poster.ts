import { ChangeDetectionStrategy, Component, computed, input, linkedSignal } from '@angular/core';
import { LucideFilm, LucideTv } from '@lucide/angular';
import { TitleSummary } from '../../../core/api/api';
import { preview } from '../images';

const TONES = 5;

/** The same genre keeps the same colour from one screen to the next. */
export function toneOf(genres: readonly string[]): number {
  return [...(genres[0] ?? '')].reduce((sum, letter) => sum + letter.charCodeAt(0), 0) % TONES;
}

/** The poster, or where TMDB has none, a drawn cover with the name on it. */
@Component({
  selector: 'app-poster',
  imports: [LucideFilm, LucideTv],
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { '[attr.data-tone]': 'tone()', '[class.large]': 'large()' },
  templateUrl: './poster.html',
  styleUrl: './poster.css',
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
    // A card is about 180 pixels wide: the preview is enough even on a sharp screen.
    const sources = full ? [this.large() ? full : preview(full), full] : [];
    return sources[this.attempt()] ?? null;
  });

  protected readonly small = computed(() => preview(this.title().poster ?? ''));

  protected failed(): void {
    this.attempt.update((n) => n + 1);
  }

  protected readonly tone = computed(() => toneOf(this.title().genres));
}
