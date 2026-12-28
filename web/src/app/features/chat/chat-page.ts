import { LucideDynamicIcon, LucideSend } from '@lucide/angular';
import {
  ChangeDetectionStrategy,
  Component,
  ElementRef,
  afterRenderEffect,
  inject,
  viewChild,
} from '@angular/core';
import { MessageBubble } from '../../shared/ui/message-bubble';
import { TitleCard } from '../../shared/ui/title-card';
import { AccountStore } from '../account/account.store';
import { ChatStore } from './chat.store';
import { iconFor } from './option-icon';

/** The chat screen (FR-51). */
import { I18n } from '../../core/i18n';

@Component({
  selector: 'app-chat-page',
  imports: [TitleCard, MessageBubble, LucideDynamicIcon, LucideSend],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <h1 class="visually-hidden">{{ t('findTitle') }}</h1>
    <div class="log" role="log" [attr.aria-label]="t('conversation')">
      @for (message of chat.messages(); track $index) {
        <app-message-bubble [text]="message.text" [mine]="message.from === 'customer'" />
        @if (message.cards?.length) {
          <div class="cards">
            @for (card of message.cards; track card.id) {
              <app-title-card [title]="card" [reason]="card.reason" />
            }
          </div>
        }
      }
      @if (chat.busy()) {
        <p class="typing">
          <span class="visually-hidden">{{ t('typing') }}</span>
          <i></i><i></i><i></i>
        </p>
      }
      @if (chat.options().length) {
        <div class="options" role="group" [attr.aria-label]="t('shortcuts')">
          @for (option of chat.options(); track option) {
            <button type="button" class="quiet" (click)="chat.send(option)">
              <svg [lucideIcon]="iconFor(option)" [size]="18"></svg>
              {{ option }}
            </button>
          }
        </div>
      }
    </div>
    <form (submit)="send($event, box)">
      <label for="message" class="visually-hidden">{{ t('message') }}</label>
      <div class="row">
        <input
          #box
          id="message"
          type="text"
          maxlength="500"
          autocomplete="off"
          enterkeyhint="send"
          [placeholder]="t('example')"
        />
        <button type="submit" [disabled]="chat.busy()">
          <svg lucideSend [size]="18"></svg> {{ t('send') }}
        </button>
      </div>
    </form>
    <div #end></div>
  `,
  styles: `
    /* The conversation starts next to the box where one types, and grows upwards. */
    :host {
      width: 100%;
      max-width: var(--column);
      margin: 0 auto;
      display: flex;
      flex: 1;
      flex-direction: column;
    }
    .log {
      display: flex;
      flex: 1;
      flex-direction: column;
      justify-content: flex-end;
      align-items: flex-start;
    }
    app-message-bubble.mine {
      align-self: flex-end;
    }
    form {
      position: sticky;
      bottom: 0;
      padding: 12px 0 16px;
      background: var(--paper);
    }
    .cards {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(140px, 1fr));
      gap: 12px;
      width: 100%;
      margin-bottom: 16px;
    }
    .options {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-bottom: 8px;
      animation: arrive 180ms ease-out;
    }
    .typing {
      display: flex;
      gap: 4px;
      margin: 0 0 8px;
      padding: 14px;
    }
    .typing i {
      width: 6px;
      height: 6px;
      border-radius: 50%;
      background: var(--ink-muted);
      animation: blink 1s ease-in-out infinite alternate;
    }
    .typing i:nth-of-type(2) {
      animation-delay: 0.2s;
    }
    .typing i:nth-of-type(3) {
      animation-delay: 0.4s;
    }
    @keyframes blink {
      to {
        opacity: 0.25;
      }
    }
  `,
})
export class ChatPage {
  private readonly i18n = inject(I18n);
  protected readonly t = this.i18n.t;
  protected readonly chat = inject(ChatStore);
  protected readonly iconFor = iconFor;
  private readonly end = viewChild.required<ElementRef<HTMLElement>>('end');

  constructor() {
    const account = inject(AccountStore).account();
    this.chat.start(account?.id ?? '', account?.last ?? null);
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
