"""HTTP routes of the Product Service."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas import (
    BatchProduct,
    BatchRequest,
    BatchResponse,
    CategoryIn,
    CategoryOut,
    CategoryPage,
    ProductIn,
    ProductOut,
    ProductPage,
)
from app.application.products import ProductData, ProductService
from app.core.errors import error_responses
from app.core.features import FeatureFlags
from app.core.security import CurrentUser, get_current_user, get_optional_user, require_role
from app.domain.models import Origin
from app.infrastructure.db import get_session
from app.infrastructure.repositories import SqlCatalogue

FEATURE_DEFAULTS = {"zts_shop_enabled": True}
flags = FeatureFlags("", FEATURE_DEFAULTS)  # replaced in main.create_app()


def get_flags() -> FeatureFlags:
    return flags


def get_product_service(session: AsyncSession = Depends(get_session)) -> ProductService:
    return ProductService(SqlCatalogue(session))


Service = Annotated[ProductService, Depends(get_product_service)]
Flags = Annotated[FeatureFlags, Depends(get_flags)]
OptionalUser = Annotated[CurrentUser | None, Depends(get_optional_user)]
User = Annotated[CurrentUser, Depends(get_current_user)]
Admin = Annotated[CurrentUser, Depends(require_role("admin"))]
Limit = Annotated[int, Query(ge=1, le=200, description="Največje število zapisov")]
Offset = Annotated[int, Query(ge=0, description="Odmik od začetka seznama")]

products = APIRouter(prefix="/api/products", tags=["products"])
categories = APIRouter(prefix="/api/categories", tags=["categories"])
internal = APIRouter(prefix="/internal", tags=["internal"])


def _is_admin(user: CurrentUser | None) -> bool:
    return user is not None and user.has_role("admin")


@products.get(
    "",
    response_model=ProductPage,
    summary="Katalog izdelkov",
    description=(
        "Javna končna točka. Vrne aktivne izdelke; filtra `category` (id kategorije) in `origin` "
        "(`ROD` ali `ZTS`). Če je zastavica `zts_shop_enabled` izklopljena, so izdelki ZTS skriti. "
        "Administrator lahko z `include_inactive=true` vidi tudi neaktivne izdelke."
    ),
    responses=error_responses(401, 422, e401="Poslan žeton ni veljaven."),
)
async def list_products(
    user: OptionalUser,
    service: Service,
    feature_flags: Flags,
    category: Annotated[UUID | None, Query(description="Id kategorije")] = None,
    origin: Annotated[Origin | None, Query(description="Izvor izdelka")] = None,
    include_inactive: Annotated[bool, Query(description="Samo za administratorje")] = False,
    limit: Limit = 50,
    offset: Offset = 0,
) -> ProductPage:
    items, total = await service.list_products(
        category_id=category, origin=origin, include_inactive=include_inactive and _is_admin(user),
        zts_enabled=feature_flags.is_enabled("zts_shop_enabled"), limit=limit, offset=offset,
    )
    return ProductPage(items=[ProductOut.model_validate(p) for p in items], total=total,
                       limit=limit, offset=offset)


@products.post(
    "",
    response_model=ProductOut,
    status_code=201,
    summary="Dodaj izdelek",
    description="Doda izdelek v katalog. Izdelek z izvorom `ZTS` mora imeti `external_url`.",
    responses=error_responses(401, 403, 422),
)
async def create_product(body: ProductIn, _: Admin, service: Service) -> ProductOut:
    return ProductOut.model_validate(await service.create_product(ProductData(**body.model_dump())))


@products.get(
    "/{product_id}",
    response_model=ProductOut,
    summary="Podrobnosti izdelka",
    description="Vrne izdelek. Neaktivni izdelki so vidni samo administratorjem.",
    responses=error_responses(401, 404, e401="Poslan žeton ni veljaven."),
)
async def get_product(product_id: UUID, user: OptionalUser, service: Service, feature_flags: Flags) -> ProductOut:
    product = await service.get_product(
        product_id, include_inactive=_is_admin(user), zts_enabled=feature_flags.is_enabled("zts_shop_enabled")
    )
    return ProductOut.model_validate(product)


@products.put(
    "/{product_id}",
    response_model=ProductOut,
    summary="Uredi izdelek",
    description="Zamenja vse podatke izdelka.",
    responses=error_responses(401, 403, 404, 422),
)
async def update_product(product_id: UUID, body: ProductIn, _: Admin, service: Service) -> ProductOut:
    return ProductOut.model_validate(await service.update_product(product_id, ProductData(**body.model_dump())))


@products.delete(
    "/{product_id}",
    status_code=204,
    summary="Odstrani izdelek",
    description="Mehko brisanje: izdelek dobi `is_active=false` in izgine iz javnega kataloga.",
    responses=error_responses(401, 403, 404),
)
async def delete_product(product_id: UUID, _: Admin, service: Service) -> Response:
    await service.deactivate_product(product_id)
    return Response(status_code=204)


@categories.get(
    "",
    response_model=CategoryPage,
    summary="Seznam kategorij",
    description="Javna končna točka; kategorije po abecedi.",
)
async def list_categories(service: Service, limit: Limit = 200, offset: Offset = 0) -> CategoryPage:
    items = await service.list_categories()
    page = items[offset:offset + limit]
    return CategoryPage(items=[CategoryOut.model_validate(c) for c in page], total=len(items),
                        limit=limit, offset=offset)


@categories.post(
    "",
    response_model=CategoryOut,
    status_code=201,
    summary="Dodaj kategorijo",
    description="Ustvari novo kategorijo izdelkov. Ime mora biti enolično.",
    responses=error_responses(401, 403, 409, 422, e409="Kategorija s tem imenom že obstaja."),
)
async def create_category(body: CategoryIn, _: Admin, service: Service) -> CategoryOut:
    return CategoryOut.model_validate(await service.create_category(body.name))


@internal.post(
    "/products/batch",
    response_model=BatchResponse,
    summary="Podatki o izdelkih (interno)",
    description=(
        "Kliče ga Order Service ob oddaji naročila: vrne trenutno ceno, izvor, zalogo in aktivnost "
        "izdelkov. Neznani id-ji v odgovoru manjkajo. Pot ni izpostavljena prek prehoda; kljub temu "
        "zahteva veljaven JWT, ki ga posreduje klicoča storitev."
    ),
    responses=error_responses(401, 422),
)
async def batch(body: BatchRequest, _: User, service: Service) -> BatchResponse:
    items = await service.batch(body.ids)
    return BatchResponse(items=[BatchProduct.model_validate(p) for p in items])
