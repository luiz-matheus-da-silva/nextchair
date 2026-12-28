import {
  ChangeDetectionStrategy,
  Component,
  ElementRef,
  computed,
  inject,
  input,
  model,
  viewChild,
} from '@angular/core';
import { LucideMessageCircle, LucideX } from '@lucide/angular';
import { I18n } from '../../../core/i18n/i18n';
import { Conversation } from '../conversation/conversation';
import { Viewing } from './viewing';

/**
 * The conversation beside the page, so that one can ask without leaving what one is looking at
 * (FR-101). Not a modal: the page stays in use. Small screens keep the chat tab instead.
 */
@Component({
  selector: 'app-chat-dock',
  imports: [Conversation, LucideMessageCircle, LucideX],
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { '(keydown.escape)': 'close()' },
  templateUrl: './chat-dock.html',
  styleUrl: './chat-dock.css',
})
export class ChatDock {
  protected readonly t = inject(I18n).t;
  private readonly viewing = inject(Viewing);
  readonly open = model(false);
  /** Whether this screen is one the panel belongs to. */
  readonly offered = input(false);
  protected readonly about = computed(() => this.viewing.title());
  private readonly trigger = viewChild<ElementRef<HTMLButtonElement>>('trigger');

  protected close(): void {
    this.open.set(false);
    // The button comes back with the next render; focus returns to where it started.
    setTimeout(() => this.trigger()?.nativeElement.focus());
  }
}
