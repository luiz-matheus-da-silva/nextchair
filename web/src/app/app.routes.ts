import { Routes } from '@angular/router';
import { needsAccount } from './core/account/account.guard';

export const routes: Routes = [
  {
    path: '',
    canActivate: [needsAccount],
    loadComponent: () => import('./features/home/home-page/home-page').then((m) => m.HomePage),
  },
  {
    path: 'chat',
    canActivate: [needsAccount],
    loadComponent: () => import('./features/chat/chat-page/chat-page').then((m) => m.ChatPage),
  },
  {
    path: 'browse',
    canActivate: [needsAccount],
    loadComponent: () =>
      import('./features/titles/catalogue-page/catalogue-page').then((m) => m.CataloguePage),
  },
  {
    path: 'watchlist',
    canActivate: [needsAccount],
    loadComponent: () =>
      import('./features/watchlist/watchlist-page/watchlist-page').then((m) => m.WatchlistPage),
  },
  {
    path: 'reviews',
    canActivate: [needsAccount],
    loadComponent: () =>
      import('./features/reviews/reviews-page/reviews-page').then((m) => m.ReviewsPage),
  },
  // The name after the ID is for people and search engines; the ID alone finds the title.
  {
    path: 'titles/:id/:slug',
    canActivate: [needsAccount],
    loadComponent: () => import('./features/titles/title-page/title-page').then((m) => m.TitlePage),
  },
  {
    path: 'titles/:id',
    canActivate: [needsAccount],
    loadComponent: () => import('./features/titles/title-page/title-page').then((m) => m.TitlePage),
  },
  {
    path: 'account',
    loadComponent: () =>
      import('./features/account/account-page/account-page').then((m) => m.AccountPage),
  },
  {
    path: 'unavailable',
    loadComponent: () => import('./features/error/error-page/error-page').then((m) => m.ErrorPage),
  },
  {
    path: '**',
    loadComponent: () => import('./features/error/error-page/error-page').then((m) => m.ErrorPage),
  },
];
