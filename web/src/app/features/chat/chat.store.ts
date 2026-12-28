import { Injectable, computed, inject, signal } from '@angular/core';
import { Api } from '../../core/api';
import { Message } from './message';

export const GREETING =
  'Ask about services and opening hours, or book, move and cancel appointments.';
/** How the server's welcome begins (FR-57). */
const WELCOME_START = 'Hello! I can help you';

/** First steps for someone who does not know what to type. Each is sent as a message. */
export const STARTERS = [
  { label: 'Book an appointment', icon: 'book', text: 'I want to book an appointment' },
  {
    label: 'Services and prices',
    icon: 'prices',
    text: 'What services do you offer and how much are they?',
  },
  { label: 'Opening hours', icon: 'hours', text: 'What are your opening hours?' },
  { label: 'My appointments', icon: 'mine', text: 'What are my appointments?' },
] as const;

const UNREACHABLE = 'I could not be reached. Please try again in a moment.';

/** The conversation on screen. Only this calls the API for chat. */
@Injectable()
export class ChatStore {
  private readonly api = inject(Api);
  private readonly list = signal<readonly Message[]>([]);
  private readonly waiting = signal(false);
  readonly messages = this.list.asReadonly();
  readonly busy = this.waiting.asReadonly();
  /** The server ends every confirmation this way. */
  readonly asksYesOrNo = computed(() => {
    const last = this.list().at(-1);
    return last?.from === 'assistant' && last.text.trimEnd().endsWith('(yes/no)');
  });

  readonly offersStarters = computed(() => {
    const last = this.list().at(-1);
    return (
      last?.from === 'assistant' && (last.text === GREETING || last.text.startsWith(WELCOME_START))
    );
  });

  start(pending: string | null): void {
    const greeting = pending ? `Where we stopped:\n${pending}` : GREETING;
    this.list.set([{ from: 'assistant', text: greeting }]);
  }

  send(text: string): void {
    // One message at a time, so that a double click cannot send a second "yes".
    if (this.waiting() || !text.trim()) {
      return;
    }
    this.add({ from: 'customer', text: text.trim() });
    this.waiting.set(true);
    this.api.send(text.trim()).subscribe({
      next: ({ reply }) => this.finish(reply),
      error: () => this.finish(UNREACHABLE),
    });
  }

  private finish(reply: string): void {
    this.add({ from: 'assistant', text: reply });
    this.waiting.set(false);
  }

  private add(message: Message): void {
    this.list.update((messages) => [...messages, message]);
  }
}
