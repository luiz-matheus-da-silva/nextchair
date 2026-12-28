import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import { spans } from './spans';

/** Text with its bold and italic. */
@Component({
  selector: 'app-rich-text',
  changeDetection: ChangeDetectionStrategy.OnPush,
  // On one line: where line breaks are kept, the template's own would show.
  // prettier-ignore
  template: `@for (s of parts(); track $index) {<span [class.bold]="s.bold" [class.italic]="s.italic">{{ s.text }}</span>}`,
  styles: `
    .bold {
      font-weight: 700;
    }
    .italic {
      font-style: italic;
    }
  `,
})
export class RichText {
  readonly text = input.required<string>();
  protected readonly parts = computed(() => spans(this.text()));
}
