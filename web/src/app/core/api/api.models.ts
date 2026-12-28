import { Language } from '../i18n/language';

/** What the API sends and receives. */
export interface Answer {
  readonly reply: string;
  /** What can be answered with, besides free text. */
  readonly options: readonly string[];
  /** Titles the reply lists, to draw as posters. */
  readonly cards: readonly Card[];
  /** No model could answer. */
  readonly unavailable?: boolean;
}

export interface Card extends TitleSummary {
  readonly reason: string;
}

export interface Account {
  readonly id: string;
  readonly name: string;
  readonly language: Language;
  /** The last thing said, or the welcome. */
  readonly last: Answer;
}

export interface TitleSummary {
  readonly id: string;
  readonly name: string;
  readonly year: number;
  readonly kind: 'movie' | 'series';
  readonly genres: readonly string[];
  readonly stars: number | null;
  readonly verdict: 'liked' | 'disliked' | 'seen' | null;
  readonly in_watchlist: boolean;
  /** TMDB's audience score out of 10. */
  readonly score?: number | null;
  readonly votes?: number;
  /** Addresses of the images, when TMDB has them. */
  readonly poster: string | null;
  readonly backdrop?: string | null;
}

export interface Review {
  readonly stars: number;
  readonly text: string;
  /** What the assistant read in the text. */
  readonly praised: readonly string[];
  readonly criticised: readonly string[];
}

/** Written by someone else, on TMDB. */
export interface PublicReview {
  readonly author: string;
  readonly text: string;
  /** Out of 10. */
  readonly score: number | null;
  readonly written: string;
  readonly url: string;
}

export interface Offer {
  readonly service: string;
  readonly way: 'stream' | 'rent' | 'buy';
  readonly logo: string | null;
}

export interface TitleDetail extends TitleSummary {
  readonly offers?: readonly Offer[];
  readonly keywords?: readonly string[];
  readonly public_reviews?: readonly PublicReview[];
  readonly description: string;
  readonly synopsis?: string | null;
  readonly synopsis_url?: string | null;
  readonly directors: readonly string[];
  readonly cast: readonly string[];
  /** A photo's address, by the person's name. */
  readonly photos?: Readonly<Record<string, string>>;
  readonly review: Review | null;
}

export interface ReviewedTitle {
  readonly title: TitleSummary;
  readonly stars: number;
  readonly text: string;
  readonly written_at: string | null;
}

export interface ReviewPage {
  readonly items: readonly ReviewedTitle[];
  readonly next_cursor: string | null;
  readonly total: number;
}

export interface TitlePage {
  readonly items: readonly TitleSummary[];
  readonly next_cursor: string | null;
  readonly total: number;
}

export interface Facets {
  readonly genres: readonly string[];
  readonly decades: readonly number[];
  readonly services: readonly { readonly key: string; readonly name: string }[];
  /** Two-letter codes of the original languages. */
  readonly languages: readonly string[];
  /** True when posters are shown, so their source is credited. */
  readonly posters: boolean;
}

export interface Suggested extends TitleSummary {
  readonly reason: string | null;
  readonly synopsis?: string | null;
}

export interface Row {
  readonly title: string;
  readonly items: readonly TitleSummary[];
}

export interface Home {
  readonly personal: boolean;
  readonly reviews: number;
  readonly pick: Suggested | null;
  readonly rows: readonly Row[];
}

export interface TitleFilters {
  readonly q?: string;
  readonly kind?: string;
  readonly genre?: string;
  readonly decade?: string;
  readonly service?: string;
  readonly language?: string;
  readonly min_score?: string;
  readonly sort?: string;
}
