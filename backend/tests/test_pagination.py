"""Pagination parameters are bounded."""

import pytest
from pydantic import ValidationError

from app.schemas.common import MAX_PAGE_SIZE, Page, PageParams


def test_page_params_default_to_first_page() -> None:
    params = PageParams()

    assert (params.limit, params.offset) == (20, 0)


@pytest.mark.parametrize(
    "values", [{"limit": 0}, {"limit": MAX_PAGE_SIZE + 1}, {"offset": -1}]
)
def test_page_params_reject_out_of_range_values(values: dict[str, int]) -> None:
    with pytest.raises(ValidationError):
        PageParams.model_validate(values)


def test_page_holds_items_and_totals() -> None:
    page = Page[int](items=[1, 2], total=5, limit=2, offset=0)

    assert page.model_dump() == {"items": [1, 2], "total": 5, "limit": 2, "offset": 0}
