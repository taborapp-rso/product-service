"""Catalogue use cases."""

from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID, uuid4

from app.application.ports import Catalogue, CategoryNameTakenError
from app.domain.errors import ConflictError, NotFoundError, RuleViolationError
from app.domain.models import Category, Origin, Product, utcnow


@dataclass
class ProductData:
    name: str
    description: str
    category_id: UUID | None
    price_eur: Decimal
    image_url: str | None
    sizes: list[str]
    stock: int
    origin: Origin
    external_url: str | None
    is_active: bool = True


class ProductService:
    def __init__(self, catalogue: Catalogue) -> None:
        self._catalogue = catalogue

    async def list_categories(self) -> list[Category]:
        return await self._catalogue.list_categories()

    async def create_category(self, name: str) -> Category:
        category = Category(id=uuid4(), name=name.strip())
        try:
            await self._catalogue.add_category(category)
            await self._catalogue.commit()
        except CategoryNameTakenError as exc:
            raise ConflictError("Kategorija s tem imenom že obstaja.", "category_exists") from exc
        return category

    async def list_products(
        self,
        *,
        category_id: UUID | None,
        origin: Origin | None,
        include_inactive: bool,
        zts_enabled: bool,
        limit: int,
        offset: int,
    ) -> tuple[list[Product], int]:
        return await self._catalogue.list_products(
            category_id=category_id, origin=origin, include_inactive=include_inactive,
            include_zts=zts_enabled, limit=limit, offset=offset,
        )

    async def get_product(self, product_id: UUID, *, include_inactive: bool, zts_enabled: bool) -> Product:
        product = await self._catalogue.get_product(product_id)
        hidden = product is not None and (
            (not product.is_active and not include_inactive) or (product.origin == Origin.ZTS and not zts_enabled)
        )
        if product is None or hidden:
            raise NotFoundError("Izdelek ne obstaja.", "product_not_found")
        return product

    async def _check_category(self, category_id: UUID | None) -> None:
        if category_id is not None and not await self._catalogue.get_category(category_id):
            raise RuleViolationError("Izbrana kategorija ne obstaja.", "category_not_found")

    async def create_product(self, data: ProductData) -> Product:
        await self._check_category(data.category_id)
        now = utcnow()
        product = Product(id=uuid4(), created_at=now, updated_at=now, **data.__dict__)
        product.validate()
        await self._catalogue.add_product(product)
        await self._catalogue.commit()
        return await self._reload(product.id)

    async def update_product(self, product_id: UUID, data: ProductData) -> Product:
        product = await self._catalogue.get_product(product_id)
        if not product:
            raise NotFoundError("Izdelek ne obstaja.", "product_not_found")
        await self._check_category(data.category_id)
        for field, value in data.__dict__.items():
            setattr(product, field, value)
        product.updated_at = utcnow()
        product.validate()
        await self._catalogue.save_product(product)
        await self._catalogue.commit()
        return await self._reload(product_id)

    async def deactivate_product(self, product_id: UUID) -> None:
        """DELETE is a soft delete: orders keep referring to the product."""
        product = await self._catalogue.get_product(product_id)
        if not product:
            raise NotFoundError("Izdelek ne obstaja.", "product_not_found")
        product.is_active = False
        product.updated_at = utcnow()
        await self._catalogue.save_product(product)
        await self._catalogue.commit()

    async def batch(self, product_ids: list[UUID]) -> list[Product]:
        """Internal lookup for the Order Service; unknown ids are simply missing from the result."""
        return await self._catalogue.get_products(product_ids)

    async def _reload(self, product_id: UUID) -> Product:
        product = await self._catalogue.get_product(product_id)
        assert product is not None
        return product
