"""Interfaces the application layer needs; implemented in the infrastructure layer."""

from typing import Protocol
from uuid import UUID

from app.domain.models import Category, Origin, Product


class CategoryNameTakenError(Exception):
    pass


class Catalogue(Protocol):
    async def list_categories(self) -> list[Category]: ...
    async def get_category(self, category_id: UUID) -> Category | None: ...
    async def add_category(self, category: Category) -> None: ...

    async def add_product(self, product: Product) -> None: ...
    async def save_product(self, product: Product) -> None: ...
    async def get_product(self, product_id: UUID) -> Product | None: ...
    async def get_products(self, product_ids: list[UUID]) -> list[Product]: ...
    async def list_products(
        self,
        *,
        category_id: UUID | None,
        origin: Origin | None,
        include_inactive: bool,
        include_zts: bool,
        limit: int,
        offset: int,
    ) -> tuple[list[Product], int]: ...

    async def commit(self) -> None: ...
