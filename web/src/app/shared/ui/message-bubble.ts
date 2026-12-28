import { ChangeDetectionStrategy, Component, inject, input } from '@angular/core';

/** One chat message. Presentational: it only shows what it is given. */
import { I18n } from '../../core/i18n';

@Component({
  selector: 'app-message-bubble',
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { '[class.mine]': 'mine()' },
  template: `
    <span class="visually-hidden">{{ mine() ? t('you') : 'NextWatch' }}: </span>
    <p>{{ text() }}</p>
  `,
  styles: `
    :host {
      display: block;
      width: fit-content;
      max-width: 85%;
      margin-bottom: 8px;
      padding: 10px 14px;
      /* The corner on the speaker's side is square, like a tail. */
      border-bottom-left-radius: 2px;
      animation: arrive 180ms ease-out;
      border: 1px solid var(--line);
      border-radius: var(--radius-card);
      background: var(--surface);
    }
    :host(.mine) {
      margin-left: auto;
      border-bottom-left-radius: var(--radius-card);
      border-bottom-right-radius: 2px;
      border-color: var(--accent);
      background: var(--accent);
      color: var(--accent-ink);
    }
    p {
      margin: 0;
      /* Replies list times on separate lines. */
      white-space: pre-line;
      font-variant-numeric: tabular-nums;
    }
  `,
})
export class MessageBubble {
  protected readonly t = inject(I18n).t;
  readonly text = input.required<string>();
  readonly mine = input(false);
}
