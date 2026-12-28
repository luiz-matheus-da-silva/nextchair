import {
  LucideBookmark,
  LucideBookmarkMinus,
  LucideBookmarkPlus,
  LucideChevronRight,
  LucideEye,
  LucideFilm,
  LucideShuffle,
  LucideSparkles,
  LucideThumbsDown,
  LucideThumbsUp,
  LucideTv,
  LucideUndo2,
  LucideUser,
} from '@lucide/angular';

const ICONS = {
  'Recommend a movie': LucideFilm,
  'Recommend a series': LucideTv,
  'My watchlist': LucideBookmark,
  'What you know about me': LucideUser,
  'Add to watchlist': LucideBookmarkPlus,
  'Remove from watchlist': LucideBookmarkMinus,
  'I liked it': LucideThumbsUp,
  'Not for me': LucideThumbsDown,
  'I have seen it': LucideEye,
  'More like this': LucideSparkles,
  'Something else': LucideShuffle,
  Undo: LucideUndo2,
};

/** A picture beside the label, never instead of it. Titles and genres get a plain arrow. */
export function iconFor(option: string) {
  return ICONS[option as keyof typeof ICONS] ?? LucideChevronRight;
}
