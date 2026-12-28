import { LucideDynamicIcon, LucideSend, LucideSparkles } from '@lucide/angular';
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
  imports: [TitleCard, MessageBubble, LucideDynamicIcon, LucideSend, LucideSparkles],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <header class="who">
      <img src="logo.svg" alt="" width="40" height="39" />
      <div>
        <h1>{{ t('findTitle') }}</h1>
        <p>{{ t('chatHint') }}</p>
      </div>
    </header>
    <div class="log" role="log" [attr.aria-label]="t('conversation')">
      @for (message of chat.messages(); track $index) {
        @let mine = message.from === 'customer';
        <div class="turn" [class.mine]="mine">
          @if (!mine) {
            <img class="avatar" src="logo.svg" alt="" width="28" height="27" />
          }
          <app-message-bubble [text]="message.text" [mine]="mine" />
        </div>
        @if (message.cards?.length) {
          <div class="cards">
            @for (card of message.cards; track card.id) {
              <app-title-card [title]="card" [reason]="card.reason" class="enter" />
            }
          </div>
        }
      }
      @if (chat.busy()) {
        <div class="turn">
          <img class="avatar" src="logo.svg" alt="" width="28" height="27" />
          <p class="typing">
            <span class="visually-hidden">{{ t('typing') }}</span>
            <i></i><i></i><i></i>
          </p>
        </div>
      }
      @if (chat.messages().length <= 1 && !chat.busy()) {
        <div class="starters">
          @for (key of examples; track key) {
            <button type="button" class="quiet" (click)="chat.send(t(key))">
              <svg lucideSparkles [size]="20"></svg>
              {{ t(key) }}
            </button>
          }
        </div>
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
      <div class="composer">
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
          <svg lucideSend [size]="18"></svg> <span>{{ t('send') }}</span>
        </button>
      </div>
    </form>
    <div #end></div>
  `,
  styles: `
    :host {
      width: 100%;
      max-width: 820px;
      margin: 0 auto;
      display: flex;
      flex: 1;
      flex-direction: column;
    }
    .who {
      display: flex;
      align-items: center;
      gap: 12px;
      padding: 8px 0 16px;
      border-bottom: 1px solid var(--line);
    }
    h1 {
      margin: 0;
      font-size: 1.25rem;
    }
    .who p {
      margin: 0;
      color: var(--ink-muted);
      font-size: 0.875rem;
    }
    /* The conversation starts next to the box where one types, and grows upwards. */
    .log {
      display: flex;
      flex: 1;
      flex-direction: column;
      justify-content: flex-end;
      padding-top: 16px;
    }
    .turn {
      display: flex;
      align-items: flex-end;
      gap: 8px;
      margin-bottom: 4px;
    }
    .turn.mine {
      justify-content: flex-end;
    }
    .avatar {
      flex: none;
      margin-bottom: 10px;
    }
    /* Replies and what belongs to them line up past the avatar. */
    .cards,
    .options,
    .starters {
      margin-left: 36px;
    }
    .cards {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(140px, 1fr));
      gap: 12px;
      margin-top: 4px;
      margin-bottom: 16px;
    }
    .starters {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 12px;
      margin-top: 8px;
      margin-bottom: 12px;
    }
    .starters button {
      flex-direction: column;
      align-items: flex-start;
      justify-content: flex-start;
      gap: 12px;
      min-height: 112px;
      padding: 16px;
      border-color: var(--line);
      border-radius: var(--radius-card);
      line-height: 1.35;
      text-align: left;
    }
    .starters svg {
      color: var(--accent);
    }
    .options {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-bottom: 8px;
      animation: arrive 180ms ease-out;
    }
    .options button {
      padding: 0 16px;
      border-color: var(--line);
      border-radius: 999px;
    }
    .options svg {
      color: var(--accent);
    }
    .typing {
      display: flex;
      gap: 4px;
      margin: 0 0 8px;
      padding: 16px;
      border: 1px solid var(--line);
      border-radius: var(--radius-card);
      background: var(--surface);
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
    form {
      position: sticky;
      bottom: var(--tabs);
      padding: 12px 0 16px;
      background: var(--paper);
    }
    .composer {
      display: flex;
      gap: 8px;
      padding: 6px;
      border: 1px solid var(--line-strong);
      border-radius: 999px;
      background: var(--surface);
    }
    .composer:focus-within {
      border-color: var(--accent);
    }
    .composer input {
      padding: 0 16px;
      border: 0;
      background: transparent;
    }
    .composer input:focus-visible {
      outline: none;
    }
    .composer button {
      border-radius: 999px;
    }
    @media (max-width: 600px) {
      .cards,
      .options,
      .starters {
        margin-left: 0;
      }
      .starters {
        grid-template-columns: 1fr;
      }
      .starters button {
        flex-direction: row;
        align-items: center;
        min-height: 56px;
      }
      /* The arrow says it; the word stays for screen readers. */
      .composer button {
        width: 44px;
        padding: 0;
      }
      .composer button span {
        position: absolute;
        width: 1px;
        height: 1px;
        overflow: hidden;
        clip-path: inset(50%);
      }
    }
  `,
})
export class ChatPage {
  private readonly i18n = inject(I18n);
  protected readonly t = this.i18n.t;
  protected readonly chat = inject(ChatStore);
  protected readonly iconFor = iconFor;
  protected readonly examples = ['idea1', 'idea2', 'idea3'] as const;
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
