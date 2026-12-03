import pytest

from scripts.check_pr import problems

GOOD = "## What changed\n- Added a waiting list for people\n\n## Checked\n- 51 tests pass\n"


def test_good_description_passes():
    assert problems(GOOD) == []
    assert problems(GOOD.replace("\n", "\r\n")) == []


@pytest.mark.parametrize("body", [
    "", None, "   ", "Fixed some things",
    "## What changed\n- Added a waiting list for people\n",
    "## What changed\nTODO\n\n## Checked\nTBC\n",
    "<!-- ## What changed\nhidden hidden hidden hidden\n## Checked\nhidden hidden -->",
])
def test_poor_description_fails(body):
    assert problems(body)
