import { shortened } from './page-meta';
import { slug, titleLink } from './title-link';

describe('addresses and descriptions', () => {
  it('writes a name as an address', () => {
    expect(slug('Rocky, Um Lutador')).toBe('rocky-um-lutador');
    expect(slug('Divertida Mente 2!')).toBe('divertida-mente-2');
    expect(slug('Amélie')).toBe('amelie');
    expect(titleLink({ id: 'Q1', name: '???' })).toEqual(['/titles', 'Q1']);
  });

  it('cuts a long description at a word', () => {
    const cut = shortened('word '.repeat(60));

    expect(cut.length).toBeLessThanOrEqual(155);
    expect(cut.endsWith('word…')).toBe(true);
  });
});
