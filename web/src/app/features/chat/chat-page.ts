import {
  LucideCalendarDays,
  LucideCalendarPlus,
  LucideCheck,
  LucideClock,
  LucideSend,
  LucideTag,
  LucideX,
} from '@lucide/angular';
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
import { ChatStore, STARTERS } from './chat.store';

/** The chat screen (FR-51). */
@Component({
  selector: 'app-chat-page',
  imports: [
    MessageBubble,
    LucideCalendarDays,
    LucideCalendarPlus,
    LucideCheck,
    LucideClock,
    LucideSend,
    LucideTag,
    LucideX,
  ],
  providers: [ChatStore],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <h1 class="visually-hidden">Book your chair</h1>
    <div class="log" role="log" aria-label="Conversation">
      @for (message of chat.messages(); track $index) {
        <app-message-bubble [text]="message.text" [mine]="message.from === 'customer'" />
      }
      @if (chat.busy()) {
        <p class="typing">
          <span class="visually-hidden">NextChair is typing</span>
          <i></i><i></i><i></i>
        </p>
      }
      @if (chat.offersStarters()) {
        <div class="starters" role="group" aria-label="First steps">
          @for (starter of starters; track starter.label) {
            <button type="button" class="quiet" (click)="chat.send(starter.text)">
              @switch (starter.icon) {
                @case ('book') {
                  <svg lucideCalendarPlus [size]="18"></svg>
                }
                @case ('prices') {
                  <svg lucideTag [size]="18"></svg>
                }
                @case ('hours') {
                  <svg lucideClock [size]="18"></svg>
                }
                @case ('mine') {
                  <svg lucideCalendarDays [size]="18"></svg>
                }
              }
              {{ starter.label }}
            </button>
          }
        </div>
      }
      @if (chat.asksYesOrNo()) {
        <div class="answers">
          <button type="button" (click)="chat.send('yes')">
            <svg lucideCheck [size]="18"></svg> Yes
          </button>
          <button type="button" class="quiet" (click)="chat.send('no')">
            <svg lucideX [size]="18"></svg> No
          </button>
        </div>
      }
    </div>
    <form (submit)="send($event, box)">
      <label for="message" class="visually-hidden">Message</label>
      <div class="row">
        <input
          #box
          id="message"
          type="text"
          maxlength="500"
          autocomplete="off"
          enterkeyhint="send"
          placeholder="For example: a haircut on Friday at 2pm"
        />
        <button type="submit" [disabled]="chat.busy()">
          <svg lucideSend [size]="18"></svg> Send
        </button>
      </div>
    </form>
    <div #end></div>
  `,
  styles: `
    /* The conversation starts next to the box where one types, and grows upwards. */
    :host {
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
    .starters,
    .answers {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-bottom: 8px;
      animation: arrive 180ms ease-out;
    }
    .answers button {
      min-width: 96px;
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
  protected readonly chat = inject(ChatStore);
  protected readonly starters = STARTERS;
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
