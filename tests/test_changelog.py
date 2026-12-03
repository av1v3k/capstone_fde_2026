from scripts.update_changelog import TITLE, update

A, B = "a" * 40, "b" * 40


def test_lists_each_commit_once_newest_first():
    one = update(TITLE, [(A, "V", "feat: first")], "2026-12-03")
    two = update(one, [(B, "V", "fix: second"), (A, "V", "feat: first")], "2026-12-04")
    assert two.index("fix: second") < two.index("feat: first")
    assert two.count(A) == 1 and two.count("# Changelog") == 1


def test_running_again_changes_nothing():
    one = update(TITLE, [(A, "V", "feat: first")], "2026-12-03")
    assert update(one, [(A, "V", "feat: first")], "2026-12-05") == one


def test_skips_the_changelogs_own_commits():
    assert update(TITLE, [(A, "bot", "chore(changelog): update")], "2026-12-03") == TITLE
