export interface Span {
  readonly text: string;
  readonly bold: boolean;
  readonly italic: boolean;
}

// One to three marks around words. Underscores inside a word are part of it.
const EMPHASIS =
  /(\*{1,3})(?=\S)([\s\S]*?\S)\1|(?<![\p{L}\p{N}])(_{1,3})(?=\S)([\s\S]*?\S)\3(?![\p{L}\p{N}])/u;

/**
 * The bits of Markdown people use in a review, as pieces to render. Written text never becomes
 * HTML: a link keeps its words only, so nothing a stranger wrote is followed or loaded.
 */
export function spans(markdown: string): readonly Span[] {
  const text = markdown
    .replace(/!?\[([^\]\n]*)\]\([^()\s]*\)/g, '$1')
    .replace(/^ {0,3}(#{1,6}|>)\s+/gm, '')
    .replace(/\r\n?/g, '\n');
  return split(text, false, false);
}

function split(text: string, bold: boolean, italic: boolean): Span[] {
  const found = EMPHASIS.exec(text);
  if (!found) {
    return text ? [{ text, bold, italic }] : [];
  }
  const marks = (found[1] ?? found[3]).length;
  const inner = found[2] ?? found[4];
  return [
    ...split(text.slice(0, found.index), bold, italic),
    ...split(inner, bold || marks >= 2, italic || marks !== 2),
    ...split(text.slice(found.index + found[0].length), bold, italic),
  ];
}
