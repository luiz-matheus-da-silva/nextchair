import { ChangeDetectionStrategy, Component, inject } from '@angular/core';
import { I18n } from '../../../core/i18n/i18n';
import { Conversation } from '../conversation/conversation';

/** The chat screen (FR-51). */
@Component({
  selector: 'app-chat-page',
  imports: [Conversation],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './chat-page.html',
  styleUrl: './chat-page.css',
})
export class ChatPage {
  protected readonly t = inject(I18n).t;
}
