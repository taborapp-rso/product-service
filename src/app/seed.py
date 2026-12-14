"""Idempotent seed data. Runs after migrations when SEED_DATA=true: `python -m app.seed`."""

import asyncio
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import func, select

from app.core.config import get_settings
from app.domain.models import utcnow
from app.infrastructure.db import get_engine, get_sessionmaker
from app.infrastructure.orm import CategoryRow, ProductRow

# Real product pages in the official ZTS shop (https://www.taborniki.si/trgovina/), checked 2026-12-11.
ZTS_SHIRT = "https://www.taborniki.si/izdelek/taborniska-srajca-odrasla-kratek-rokav/"
ZTS_HANDBOOK = "https://www.taborniki.si/izdelek/taborniske-vescine-prirocnik/"

# Product images are static files of the frontend (taborapp-frontend/public/images), served at /images/.
IMAGES = {
    "Rodova majica": "/images/majica.png",
    "Taborniška srajca (odrasla, kratek rokav)": "/images/kroj.png",
    "Taborniške veščine – priročnik": "/images/prirocnik.png",
    "Rodova rutka": "/images/rutica.jpg",
    "Rodov pulover": "/images/pulover.jpg",
    "Rodova brisača": "/images/brisaca.jpg",
    "Rodova skodelica": "/images/skodelica.jpg",
}

# (name, description, category, price, sizes, stock, origin, external_url)
PRODUCTS = [
    ("Rodova rutka", "Rutka v barvah Rodu bistre Savinje.", "Oprema", "8.00", [], 60, "ROD", None),
    ("Rodova majica", "Bombažna majica z znakom rodu.", "Oblačila", "15.00", ["S", "M", "L", "XL"], 40, "ROD", None),
    ("Rodov pulover", "Topel pulover s kapuco in rodovim našitkom.", "Oblačila", "32.00", ["S", "M", "L"], 15,
     "ROD", None),
    ("Rodova brisača", "Brisača z rodovim znakom, izdana ob 30-letnici rodu.", "Oprema", "12.00", [], 25, "ROD", None),
    ("Rodova skodelica", "Emajlirana skodelica za tabor.", "Oprema", "9.50", [], 2, "ROD", None),
    ("Taborniška srajca (odrasla, kratek rokav)", "Uradna taborniška srajca Zveze tabornikov Slovenije.", "Oblačila",
     "55.00", [], 0, "ZTS", ZTS_SHIRT),
    ("Taborniške veščine – priročnik", "Priročnik ZTS za usvajanje taborniških veščin.", "Literatura", "10.00", [], 0,
     "ZTS", ZTS_HANDBOOK),
]


async def seed() -> None:
    if not get_settings().seed_data:
        print("SEED_DATA is not enabled, skipping seed")
        return
    async with get_sessionmaker()() as session:
        if await session.scalar(select(func.count()).select_from(ProductRow)):
            print("seed data already present")
        else:
            now = utcnow()
            categories = {name: CategoryRow(id=uuid4(), name=name) for name in sorted({p[2] for p in PRODUCTS})}
            session.add_all(categories.values())
            await session.flush()
            for name, description, category, price, sizes, stock, origin, external_url in PRODUCTS:
                session.add(ProductRow(
                    id=uuid4(), name=name, description=description, category_id=categories[category].id,
                    price_eur=Decimal(price), image_url=IMAGES.get(name), sizes=sizes, stock=stock, origin=origin,
                    external_url=external_url, is_active=True, created_at=now, updated_at=now,
                ))
            await session.commit()
            print(f"seeded {len(categories)} categories and {len(PRODUCTS)} products")
    await get_engine().dispose()


if __name__ == "__main__":
    asyncio.run(seed())
