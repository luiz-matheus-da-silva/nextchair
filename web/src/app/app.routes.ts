import { Routes } from '@angular/router';
import { needsAccount } from './features/account/account.guard';

export const routes: Routes = [
  {
    path: '',
    canActivate: [needsAccount],
    loadComponent: () => import('./features/chat/chat-page').then((m) => m.ChatPage),
  },
  {
    path: 'account',
    loadComponent: () => import('./features/account/account-page').then((m) => m.AccountPage),
  },
  { path: '**', redirectTo: '' },
];
