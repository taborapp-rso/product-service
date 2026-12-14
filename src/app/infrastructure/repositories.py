"""SQLAlchemy implementation of the Catalogue port."""

from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.ports import CategoryNameTakenError
from app.domain.models import Category, Origin, Product
from app.infrastructure.orm import CategoryRow, ProductRow

_COLUMNS = ("id", "name", "description", "category_id", "price_eur", "image_url", "sizes", "stock",
            "external_url", "is_active", "created_at", "updated_at")


def _product(row: ProductRow) -> Product:
    return Product(
        id=row.id, name=row.name, description=row.description, category_id=row.category_id,
        price_eur=Decimal(row.price_eur), image_url=row.image_url, sizes=list(row.sizes or []),
        stock=row.stock, origin=Origin(row.origin), external_url=row.external_url, is_active=row.is_active,
        created_at=row.created_at, updated_at=row.updated_at,
        category_name=row.category.name if row.category else None,
    )


def _values(product: Product) -> dict[str, object]:
    values: dict[str, object] = {name: getattr(product, name) for name in _COLUMNS}
    values["origin"] = product.origin.value
    return values


class SqlCatalogue:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_categories(self) -> list[Category]:
        rows = (await self._session.scalars(select(CategoryRow).order_by(CategoryRow.name))).all()
        return [Category(id=r.id, name=r.name) for r in rows]

    async def get_category(self, category_id: UUID) -> Category | None:
        row = await self._session.get(CategoryRow, category_id)
        return Category(id=row.id, name=row.name) if row else None

    async def add_category(self, category: Category) -> None:
        self._session.add(CategoryRow(id=category.id, name=category.name))
        try:
            await self._session.flush()
        except IntegrityError as exc:
            await self._session.rollback()
            raise CategoryNameTakenError() from exc

    async def add_product(self, product: Product) -> None:
        self._session.add(ProductRow(**_values(product)))

    async def save_product(self, product: Product) -> None:
        row = await self._session.get(ProductRow, product.id)
        if row is not None:
            for name, value in _values(product).items():
                setattr(row, name, value)

    async def get_product(self, product_id: UUID) -> Product | None:
        row = await self._session.get(ProductRow, product_id, populate_existing=True)
        return _product(row) if row else None

    async def get_products(self, product_ids: list[UUID]) -> list[Product]:
        if not product_ids:
            return []
        rows = (await self._session.scalars(select(ProductRow).where(ProductRow.id.in_(product_ids)))).all()
        return [_product(r) for r in rows]

    async def list_products(
        self,
        *,
        category_id: UUID | None,
        origin: Origin | None,
        include_inactive: bool,
        include_zts: bool,
        limit: int,
        offset: int,
    ) -> tuple[list[Product], int]:
        conditions = []
        if category_id is not None:
            conditions.append(ProductRow.category_id == category_id)
        if origin is not None:
            conditions.append(ProductRow.origin == origin.value)
        if not include_inactive:
            conditions.append(ProductRow.is_active.is_(True))
        if not include_zts:
            conditions.append(ProductRow.origin != Origin.ZTS.value)
        total = await self._session.scalar(select(func.count()).select_from(ProductRow).where(*conditions))
        stmt = (
            select(ProductRow).where(*conditions).order_by(ProductRow.name, ProductRow.id)
            .limit(limit).offset(offset)
        )
        rows = (await self._session.scalars(stmt)).all()
        return [_product(r) for r in rows], int(total or 0)

    async def commit(self) -> None:
        await self._session.commit()
