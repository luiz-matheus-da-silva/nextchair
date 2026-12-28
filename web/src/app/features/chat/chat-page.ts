import {
  ChangeDetectionStrategy,
  Component,
  ElementRef,
  afterRenderEffect,
  inject,
  viewChild,
} from '@angular/core';
import { MessageBubble } from '../../shared/ui/message-bubble';
import { AccountStore } from '../account/account.store';
import { ChatStore } from './chat.store';

/** The chat screen (FR-51). */
@Component({
  selector: 'app-chat-page',
  imports: [MessageBubble],
  providers: [ChatStore],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <h1>Book your chair</h1>
    <div role="log" aria-label="Conversation">
      @for (message of chat.messages(); track $index) {
        <app-message-bubble [text]="message.text" [mine]="message.from === 'customer'" />
      }
      @if (chat.busy()) {
        <p class="hint">NextChair is typing…</p>
      }
      @if (chat.asksYesOrNo()) {
        <div class="row answers">
          <button type="button" (click)="chat.send('yes')">Yes</button>
          <button type="button" class="quiet" (click)="chat.send('no')">No</button>
        </div>
      }
    </div>
    <form (submit)="send($event, box)">
      <label for="message">Message</label>
      <div class="row">
        <input #box id="message" type="text" maxlength="500" autocomplete="off" />
        <button type="submit" [disabled]="chat.busy()">Send</button>
      </div>
    </form>
    <div #end></div>
  `,
  styles: `
    /* The composer stays in reach however long the conversation gets. */
    form {
      position: sticky;
      bottom: 0;
      padding: 12px 0 16px;
      background: var(--paper);
    }
    .answers {
      margin-bottom: 12px;
    }
    .answers button {
      min-width: 96px;
    }
  `,
})
export class ChatPage {
  protected readonly chat = inject(ChatStore);
  private readonly end = viewChild.required<ElementRef<HTMLElement>>('end');

  constructor() {
    this.chat.start(inject(AccountStore).account()?.pending ?? null);
    // Keeps the newest message in view.
    afterRenderEffect(() => {
      this.chat.messages();
      this.end().nativeElement.scrollIntoView?.({ block: 'end' });
    });
  }

  protected send(event: Event, box: HTMLInputElement): void {
    event.preventDefault();
    if (!this.chat.busy() && box.value.trim()) {
      this.chat.send(box.value);
      box.value = '';
    }
  }
}
