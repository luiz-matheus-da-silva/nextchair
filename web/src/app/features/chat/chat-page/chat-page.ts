import { LucideDynamicIcon, LucideSend, LucideSparkles } from '@lucide/angular';
import {
  ChangeDetectionStrategy,
  Component,
  ElementRef,
  afterRenderEffect,
  inject,
  viewChild,
} from '@angular/core';
import { MessageBubble } from '../message-bubble/message-bubble';
import { TitleCard } from '../../../shared/ui/title-card/title-card';
import { AccountStore } from '../../../core/account/account.store';
import { ChatStore } from '../chat.store';
import { iconFor } from '../option-icon';

/** The chat screen (FR-51). */
import { I18n } from '../../../core/i18n/i18n';

@Component({
  selector: 'app-chat-page',
  imports: [TitleCard, MessageBubble, LucideDynamicIcon, LucideSend, LucideSparkles],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './chat-page.html',
  styleUrl: './chat-page.css',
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
