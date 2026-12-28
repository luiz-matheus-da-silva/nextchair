import { ChangeDetectionStrategy, Component, input } from '@angular/core';

/** One chat message. Presentational: it only shows what it is given. */
@Component({
  selector: 'app-message-bubble',
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { '[class.mine]': 'mine()' },
  template: `
    <span class="author">{{ mine() ? 'You' : 'NextChair' }}</span>
    <p>{{ text() }}</p>
  `,
  styles: `
    :host {
      display: block;
      width: fit-content;
      max-width: 85%;
      margin-bottom: 12px;
      padding: 8px 12px;
      border: 1px solid var(--line);
      border-radius: var(--radius-card);
      background: var(--surface);
    }
    :host(.mine) {
      margin-left: auto;
      border-color: var(--pole);
      background: var(--pole);
      color: #fff;
    }
    .author {
      font-size: 0.875rem;
      font-weight: 600;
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
  readonly text = input.required<string>();
  readonly mine = input(false);
}
