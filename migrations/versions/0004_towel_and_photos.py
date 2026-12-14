"""data: the demo patch becomes a towel; photos for the remaining demo products

The demo product "Našitek Rod bistre Savinje" is replaced by "Rodova brisača" (same id, so existing
orders keep their reference; order items store their own product name). The category "Našitki" is
removed if no product uses it any more. Images are only set where a product has none.

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-14
"""
import uuid

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

IMAGES = {
    "Rodova rutka": "/images/rutica.jpg",
    "Rodov pulover": "/images/pulover.jpg",
    "Rodova brisača": "/images/brisaca.jpg",
    "Rodova skodelica": "/images/skodelica.jpg",
}


def upgrade() -> None:
    conn = op.get_bind()
    category_id = conn.scalar(sa.text("SELECT id FROM categories WHERE name = 'Oprema'"))
    if category_id is None:
        category_id = uuid.uuid4()
        conn.execute(sa.text("INSERT INTO categories (id, name) VALUES (:id, 'Oprema')"), {"id": category_id})
    conn.execute(
        sa.text(
            "UPDATE products SET name = 'Rodova brisača', "
            "description = 'Brisača z rodovim znakom, izdana ob 30-letnici rodu.', "
            "category_id = :category_id, price_eur = 12.00, stock = 25, updated_at = now() "
            "WHERE name = 'Našitek Rod bistre Savinje' AND origin = 'ROD'"
        ),
        {"category_id": category_id},
    )
    conn.execute(sa.text(
        "DELETE FROM categories WHERE name = 'Našitki' "
        "AND NOT EXISTS (SELECT 1 FROM products WHERE products.category_id = categories.id)"
    ))
    for name, url in IMAGES.items():
        conn.execute(
            sa.text(
                "UPDATE products SET image_url = :url, updated_at = now() "
                "WHERE name = :name AND image_url IS NULL"
            ),
            {"url": url, "name": name},
        )


def downgrade() -> None:
    # Demo data change only; the towel is kept.
    pass
