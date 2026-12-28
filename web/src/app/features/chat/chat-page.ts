import { ChangeDetectionStrategy, Component, signal } from '@angular/core';
import { MessageBubble } from '../../shared/ui/message-bubble';
import { Message } from './message';

/** The chat screen. Sending arrives with the API (FR-51). */
@Component({
  selector: 'app-chat-page',
  imports: [MessageBubble],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <h1>Book your chair</h1>
    <div role="log" aria-label="Conversation">
      @for (message of messages(); track $index) {
        <app-message-bubble [text]="message.text" [mine]="message.from === 'customer'" />
      }
    </div>
    <form (submit)="$event.preventDefault()">
      <label for="message">Message</label>
      <div class="row">
        <input id="message" type="text" autocomplete="off" disabled />
        <button type="submit" disabled>Send</button>
      </div>
      <p class="hint">Sending messages is not connected yet.</p>
    </form>
  `,
  styles: `
    h1 {
      font-size: 1.5625rem;
      line-height: 2rem;
    }
    label {
      display: block;
      margin-bottom: 4px;
      font-weight: 600;
    }
    .row {
      display: flex;
      gap: 8px;
    }
    input,
    button {
      min-height: 44px;
      border: 1px solid var(--line-strong);
      border-radius: var(--radius-control);
      font: inherit;
    }
    input {
      flex: 1;
      min-width: 0;
      padding: 0 12px;
      background: var(--surface);
    }
    button {
      padding: 0 20px;
      border-color: var(--pole);
      background: var(--pole);
      color: #fff;
      font-weight: 600;
    }
    :disabled {
      opacity: 0.55;
    }
    .hint {
      font-size: 0.875rem;
      color: var(--ink-muted);
    }
  `,
})
export class ChatPage {
  protected readonly messages = signal<readonly Message[]>([
    {
      from: 'assistant',
      text: 'Ask about services and opening hours, or book, move and cancel appointments.',
    },
  ]);
}
