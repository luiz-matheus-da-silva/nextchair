import { spans } from './spans';

const shown = (text: string) =>
  spans(text).map((s) => (s.bold ? 'B:' : '') + (s.italic ? 'I:' : '') + s.text);

describe('spans', () => {
  it('reads bold, italic and both', () => {
    expect(shown('a **b** _c_ ***d***')).toEqual(['a ', 'B:b', ' ', 'I:c', ' ', 'B:I:d']);
  });

  it('leaves lone marks alone and keeps only the words of a link', () => {
    expect(shown('4* and snake_case_name')).toEqual(['4* and snake_case_name']);
    expect(shown('see [here](https://x.test) <img>')).toEqual(['see here <img>']);
  });
});
