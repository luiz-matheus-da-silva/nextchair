import { Injectable, computed, inject, signal } from '@angular/core';
import { Answer, Api } from '../../core/api';
import { Message } from './message';

const UNREACHABLE = 'I could not be reached. Please try again in a moment.';

/** Cards replace the numbered list, so only what comes before it stays as text. */
function said({ reply, cards }: Answer): Message {
  const text = cards?.length ? reply.split(/\n1\. /)[0] : reply;
  return { from: 'assistant', text, cards };
}

/** The conversation on screen. Only this calls the API for chat. */
@Injectable({ providedIn: 'root' })
export class ChatStore {
  private readonly api = inject(Api);
  private readonly list = signal<readonly Message[]>([]);
  private readonly offered = signal<readonly string[]>([]);
  private readonly waiting = signal(false);
  readonly messages = this.list.asReadonly();
  /** Shortcuts the server offers for the current reply. */
  readonly options = computed(() => {
    // A title that is already a card does not also need a button.
    const cards = this.list().at(-1)?.cards ?? [];
    const shown = new Set(cards.map((card) => `${card.name} (${card.year})`));
    return this.offered().filter((option) => !shown.has(option));
  });
  readonly busy = this.waiting.asReadonly();

  private owner: string | null = null;

  /** Keeps what is on screen when the same account comes back from another page. */
  start(account: string, last: Answer | null): void {
    if (this.owner === account) {
      return;
    }
    this.owner = account;
    this.list.set(last ? [said(last)] : []);
    this.offered.set(last?.options ?? []);
  }

  send(text: string): void {
    // One message at a time, so that a double click cannot answer twice.
    if (this.waiting() || !text.trim()) {
      return;
    }
    const previous = this.offered();
    this.add({ from: 'customer', text: text.trim() });
    this.offered.set([]);
    this.waiting.set(true);
    this.api.send(text.trim()).subscribe({
      next: (answer) => this.finish(said(answer), answer.options),
      // The shortcuts stay, so that the answer can be tried again.
      error: () => this.finish({ from: 'assistant', text: UNREACHABLE }, previous),
    });
  }

  private finish(reply: Message, options: readonly string[]): void {
    this.add(reply);
    this.offered.set(options);
    this.waiting.set(false);
  }

  private add(message: Message): void {
    this.list.update((messages) => [...messages, message]);
  }
}
