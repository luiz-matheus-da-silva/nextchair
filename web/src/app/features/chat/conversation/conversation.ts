import { LucideDynamicIcon, LucideSend, LucideSparkles } from '@lucide/angular';
import {
  ChangeDetectionStrategy,
  Component,
  ElementRef,
  afterNextRender,
  afterRenderEffect,
  inject,
  input,
  viewChild,
} from '@angular/core';
import { MessageBubble } from '../message-bubble/message-bubble';
import { TitleCard } from '../../../shared/ui/title-card/title-card';
import { AccountStore } from '../../../core/account/account.store';
import { ChatStore } from '../chat.store';
import { iconFor } from '../option-icon';

/** What was said and the box to say more (FR-51), on the chat screen and in the side panel. */
import { I18n } from '../../../core/i18n/i18n';

let fields = 0;

@Component({
  selector: 'app-conversation',
  imports: [TitleCard, MessageBubble, LucideDynamicIcon, LucideSend, LucideSparkles],
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { '[class.compact]': 'compact()' },
  templateUrl: './conversation.html',
  styleUrl: './conversation.css',
})
export class Conversation {
  /** Narrow, as in the side panel, whatever the width of the window. */
  readonly compact = input(false);
  /** The title on screen, offered as a starting point. */
  readonly about = input<string | null>(null);
  protected readonly field = `message-${++fields}`;
  private readonly i18n = inject(I18n);
  protected readonly t = this.i18n.t;
  protected readonly chat = inject(ChatStore);
  protected readonly iconFor = iconFor;
  protected readonly examples = ['idea1', 'idea2', 'idea3'] as const;
  private readonly end = viewChild.required<ElementRef<HTMLElement>>('end');
  private readonly box = viewChild.required<ElementRef<HTMLInputElement>>('box');

  constructor() {
    const account = inject(AccountStore).account();
    this.chat.start(account?.id ?? '', account?.last ?? null);
    // The side panel is opened by a button that then goes away: typing is where focus belongs.
    afterNextRender(() => {
      if (this.compact()) {
        this.box().nativeElement.focus({ preventScroll: true });
      }
    });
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
