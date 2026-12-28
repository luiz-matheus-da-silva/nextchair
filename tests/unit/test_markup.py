import pytest

from nextwatch.domain.rules.clean import markup_only, without_markup


@pytest.mark.parametrize(
    ("written", "read"),
    [
        ("***Female Rocky with a downbeat close***", "Female Rocky with a downbeat close"),
        ("**Bold** and _slanted_, <em>really</em>", "Bold and slanted, really"),
        ("## Verdict\n> see [the page](https://x.test)", "Verdict\nsee the page"),
        ("4* out of 5, snake_case_name, 2 * 3 = 6", "4* out of 5, snake_case_name, 2 * 3 = 6"),
    ],
)
def test_marks_are_dropped_and_words_kept(written: str, read: str) -> None:
    assert without_markup(written) == read


def test_html_emphasis_becomes_marks_and_other_tags_go() -> None:
    assert markup_only('<em>so</em> <b>good</b><br/><img src="x"> 2 < 3') == "*so* **good** 2 < 3"
    assert markup_only("Tom &amp; Jerry&#39;s") == "Tom & Jerry's"
