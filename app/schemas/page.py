"""Общая схема страницы списка: элементы плюс служебная информация пагинации."""

from typing import Generic, TypeVar

from pydantic import BaseModel

ItemT = TypeVar("ItemT")


class Page(BaseModel, Generic[ItemT]):
    """Страница списка."""

    items: list[ItemT]
    total: int
    page: int
    size: int
    pages: int
