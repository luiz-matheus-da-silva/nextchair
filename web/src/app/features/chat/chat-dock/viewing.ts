import { Injectable, signal } from '@angular/core';

/** The title on screen, so that the side panel can offer to talk about it. */
@Injectable({ providedIn: 'root' })
export class Viewing {
  readonly title = signal<string | null>(null);
}
