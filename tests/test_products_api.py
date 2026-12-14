from app.api import routes
from tests.conftest import ADMIN, auth


def product_payload(**overrides):
    payload = {
        "name": "Rodova majica", "description": "Majica", "category_id": None, "price_eur": "15.00",
        "image_url": None, "sizes": ["S", "M"], "stock": 10, "origin": "ROD", "external_url": None,
        "is_active": True,
    }
    payload.update(overrides)
    return payload


async def create_product(client, **overrides) -> dict:
    resp = await client.post("/api/products", json=product_payload(**overrides), headers=auth(**ADMIN))
    assert resp.status_code == 201, resp.text
    return resp.json()


ZTS = {"name": "Kroj ZTS", "origin": "ZTS", "external_url": "https://www.taborniki.si/trgovina/", "stock": 0}


async def test_health(client):
    assert (await client.get("/health/live")).status_code == 200
    assert (await client.get("/health/ready")).status_code == 200


async def test_categories(client):
    assert (await client.post("/api/categories", json={"name": "Oblačila"}, headers=auth())).status_code == 403
    created = await client.post("/api/categories", json={"name": "Oblačila"}, headers=auth(**ADMIN))
    assert created.status_code == 201
    duplicate = await client.post("/api/categories", json={"name": "Oblačila"}, headers=auth(**ADMIN))
    assert duplicate.status_code == 409
    listing = (await client.get("/api/categories")).json()
    assert [c["name"] for c in listing["items"]] == ["Oblačila"]


async def test_catalogue_is_public_and_filterable(client):
    category = (await client.post("/api/categories", json={"name": "Oblačila"}, headers=auth(**ADMIN))).json()
    shirt = await create_product(client, category_id=category["id"])
    await create_product(client, **ZTS)
    assert shirt["category_name"] == "Oblačila"
    everything = (await client.get("/api/products")).json()
    assert everything["total"] == 2
    rod = (await client.get("/api/products", params={"origin": "ROD"})).json()
    assert [p["name"] for p in rod["items"]] == ["Rodova majica"]
    by_category = (await client.get("/api/products", params={"category": category["id"]})).json()
    assert by_category["total"] == 1
    assert (await client.get(f"/api/products/{shirt['id']}")).json()["price_eur"] == "15.00"


async def test_zts_product_requires_external_url(client):
    resp = await client.post(
        "/api/products", json=product_payload(origin="ZTS", external_url=None), headers=auth(**ADMIN)
    )
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "external_url_required"


async def test_admin_only_writes_and_soft_delete(client):
    assert (await client.post("/api/products", json=product_payload(), headers=auth())).status_code == 403
    assert (await client.post("/api/products", json=product_payload())).status_code == 401
    product = await create_product(client)
    updated = await client.put(
        f"/api/products/{product['id']}", json=product_payload(price_eur="17.50", stock=3), headers=auth(**ADMIN)
    )
    assert updated.json()["price_eur"] == "17.50"
    assert (await client.delete(f"/api/products/{product['id']}", headers=auth(**ADMIN))).status_code == 204
    assert (await client.get("/api/products")).json()["total"] == 0
    assert (await client.get(f"/api/products/{product['id']}")).status_code == 404
    as_admin = await client.get("/api/products", params={"include_inactive": "true"}, headers=auth(**ADMIN))
    assert as_admin.json()["items"][0]["is_active"] is False


async def test_zts_feature_flag_hides_zts_products(client):
    await create_product(client)
    zts = await create_product(client, **ZTS)
    routes.flags.set("zts_shop_enabled", False)
    try:
        assert [p["origin"] for p in (await client.get("/api/products")).json()["items"]] == ["ROD"]
        assert (await client.get(f"/api/products/{zts['id']}")).status_code == 404
    finally:
        routes.flags.set("zts_shop_enabled", True)


async def test_internal_batch(client):
    shirt = await create_product(client)
    zts = await create_product(client, **ZTS)
    unknown = "00000000-0000-0000-0000-000000000000"
    assert (await client.post("/internal/products/batch", json={"ids": [shirt["id"]]})).status_code == 401
    resp = await client.post(
        "/internal/products/batch", json={"ids": [shirt["id"], zts["id"], unknown]}, headers=auth()
    )
    assert resp.status_code == 200
    items = {i["id"]: i for i in resp.json()["items"]}
    assert set(items) == {shirt["id"], zts["id"]}
    assert items[shirt["id"]] == {
        "id": shirt["id"], "name": "Rodova majica", "price_eur": "15.00", "origin": "ROD", "stock": 10,
        "is_active": True,
    }
