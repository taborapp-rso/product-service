"""Request and response schemas of the Product Service API."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.domain.models import Origin

_PRODUCT_INPUT_EXAMPLE = {
    "name": "Rodova majica",
    "description": "Bombažna majica z znakom Rodu bistre Savinje.",
    "category_id": "7b0c7d53-9d1b-4f3f-8f7e-0d4f5f7f9a01",
    "price_eur": "15.00",
    "image_url": None,
    "sizes": ["S", "M", "L", "XL"],
    "stock": 40,
    "origin": "ROD",
    "external_url": None,
    "is_active": True,
}
_ZTS_INPUT_EXAMPLE = {
    "name": "Taborniška srajca (odrasla, kratek rokav)",
    "description": "Uradna taborniška srajca Zveze tabornikov Slovenije.",
    "category_id": None,
    "price_eur": "55.00",
    "image_url": None,
    "sizes": [],
    "stock": 0,
    "origin": "ZTS",
    "external_url": "https://www.taborniki.si/izdelek/taborniska-srajca-odrasla-kratek-rokav/",
    "is_active": True,
}
_PRODUCT_EXAMPLE = {
    "id": "f3b1a2c4-1c2d-4e5f-8a9b-0c1d2e3f4a5b",
    **_PRODUCT_INPUT_EXAMPLE,
    "category_name": "Oblačila",
    "created_at": "2026-11-01T10:00:00Z",
    "updated_at": "2026-11-01T10:00:00Z",
}


class CategoryIn(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{"name": "Oblačila"}]})

    name: str = Field(min_length=1, max_length=100)


class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, json_schema_extra={"examples": [{
        "id": "7b0c7d53-9d1b-4f3f-8f7e-0d4f5f7f9a01", "name": "Oblačila"}]})

    id: UUID
    name: str


class CategoryPage(BaseModel):
    items: list[CategoryOut]
    total: int = Field(examples=[1])
    limit: int = Field(examples=[200])
    offset: int = Field(examples=[0])


class ProductIn(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [_PRODUCT_INPUT_EXAMPLE, _ZTS_INPUT_EXAMPLE]})

    name: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=10000)
    category_id: UUID | None = None
    price_eur: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    image_url: str | None = Field(default=None, max_length=500)
    sizes: list[str] = Field(default_factory=list)
    stock: int = Field(default=0, ge=0)
    origin: Origin = Origin.ROD
    external_url: str | None = Field(default=None, max_length=500, description="Obvezno za izdelke ZTS")
    is_active: bool = True


class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, json_schema_extra={"examples": [_PRODUCT_EXAMPLE]})

    id: UUID
    name: str
    description: str
    category_id: UUID | None
    category_name: str | None
    price_eur: Decimal
    image_url: str | None
    sizes: list[str]
    stock: int
    origin: Origin
    external_url: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class ProductPage(BaseModel):
    items: list[ProductOut]
    total: int = Field(examples=[1])
    limit: int = Field(examples=[50])
    offset: int = Field(examples=[0])


class BatchRequest(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{
        "ids": ["f3b1a2c4-1c2d-4e5f-8a9b-0c1d2e3f4a5b"]}]})

    ids: list[UUID] = Field(max_length=200)


class BatchProduct(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    price_eur: Decimal
    origin: Origin
    stock: int
    is_active: bool


class BatchResponse(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{"items": [{
        "id": "f3b1a2c4-1c2d-4e5f-8a9b-0c1d2e3f4a5b", "name": "Rodova majica", "price_eur": "15.00",
        "origin": "ROD", "stock": 40, "is_active": True}]}]})

    items: list[BatchProduct]
