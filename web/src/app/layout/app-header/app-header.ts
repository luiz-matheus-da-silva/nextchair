import { ChangeDetectionStrategy, Component, inject } from '@angular/core';
import { RouterLink, RouterLinkActive } from '@angular/router';
import {
  LucideBookmark,
  LucideHouse,
  LucideLayoutGrid,
  LucideMessageCircle,
  LucideStar,
} from '@lucide/angular';
import { AccountStore } from '../../core/account/account.store';
import { I18n } from '../../core/i18n/i18n';
import { AccountMenu } from '../account-menu/account-menu';
import { LanguagePicker } from '../language-picker/language-picker';

@Component({
  selector: 'app-header',
  imports: [
    RouterLink,
    RouterLinkActive,
    AccountMenu,
    LanguagePicker,
    LucideHouse,
    LucideLayoutGrid,
    LucideMessageCircle,
    LucideBookmark,
    LucideStar,
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './app-header.html',
  styleUrl: './app-header.css',
})
export class AppHeader {
  protected readonly t = inject(I18n).t;
  protected readonly accounts = inject(AccountStore);
}
