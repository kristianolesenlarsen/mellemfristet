"""Others' projections are not in the public repository. Tests that need them are skipped."""

import pytest

from mellemfristet import benchmarks

NEED_BENCHMARKS = ("test_benchmarks", "test_historical", "test_method", "test_structural")
SINGLE_TESTS = (
    "test_page_is_self_contained",
    "test_projection_does_not_read_benchmarks",
    "test_consensus_takes_the_others_growth_but_our_gaps",
)


def pytest_collection_modifyitems(items):
    if benchmarks.available():
        return
    skip = pytest.mark.skip(reason="others' projections are not in the public repository")
    for item in items:
        if item.path.stem in NEED_BENCHMARKS or item.originalname in SINGLE_TESTS:
            item.add_marker(skip)
