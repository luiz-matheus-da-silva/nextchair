import { ChangeDetectionStrategy, Component } from '@angular/core';
import { RouterOutlet } from '@angular/router';

@Component({
  selector: 'app-root',
  imports: [RouterOutlet],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <header>
      <span class="brand">NextChair</span>
    </header>
    <main>
      <router-outlet />
    </main>
  `,
  styles: `
    header {
      border-bottom: 1px solid var(--line);
      background: var(--surface);
      padding: 12px 16px;
    }
    .brand {
      display: block;
      max-width: var(--column);
      margin: 0 auto;
      font-weight: 700;
      color: var(--pole);
    }
    main {
      max-width: var(--column);
      margin: 0 auto;
      padding: 16px;
    }
  `,
})
export class App {}
