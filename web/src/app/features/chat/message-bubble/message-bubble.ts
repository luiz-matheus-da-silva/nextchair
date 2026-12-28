import { ChangeDetectionStrategy, Component, inject, input } from '@angular/core';

/** One chat message. Presentational: it only shows what it is given. */
import { I18n } from '../../../core/i18n/i18n';

@Component({
  selector: 'app-message-bubble',
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { '[class.mine]': 'mine()' },
  template: `
    <span class="visually-hidden">{{ mine() ? t('you') : 'NextWatch' }}: </span>
    <p>{{ text() }}</p>
  `,
  styleUrl: './message-bubble.css',
})
export class MessageBubble {
  protected readonly t = inject(I18n).t;
  readonly text = input.required<string>();
  readonly mine = input(false);
}
