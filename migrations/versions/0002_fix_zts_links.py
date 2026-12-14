"""data fix: ZTS products pointed to a non-existent shop host

The demo data used https://trgovina.taborniki.si/, which does not resolve. The official ZTS shop is
https://www.taborniki.si/trgovina/ with product pages under /izdelek/. The two demo ZTS products
are replaced by real products from that shop; any other link to the old host goes to the shop.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-11
"""
import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

OLD_HOST = "https://trgovina.taborniki.si%"
SHOP = "https://www.taborniki.si/trgovina/"

# old demo name -> (new name, description, price, product page)
REPLACEMENTS = {
    "Taborniški kroj ZTS": (
        "Taborniška srajca (odrasla, kratek rokav)",
        "Uradna taborniška srajca Zveze tabornikov Slovenije.",
        "55.00",
        "https://www.taborniki.si/izdelek/taborniska-srajca-odrasla-kratek-rokav/",
    ),
    "Priročnik za vodnike ZTS": (
        "Taborniške veščine – priročnik",
        "Priročnik ZTS za usvajanje taborniških veščin.",
        "10.00",
        "https://www.taborniki.si/izdelek/taborniske-vescine-prirocnik/",
    ),
}


def upgrade() -> None:
    conn = op.get_bind()
    for old_name, (name, description, price, url) in REPLACEMENTS.items():
        conn.execute(
            sa.text(
                "UPDATE products SET name = :name, description = :description, price_eur = :price, "
                "external_url = :url, updated_at = now() "
                "WHERE origin = 'ZTS' AND name = :old_name AND external_url LIKE :old_host"
            ),
            {"name": name, "description": description, "price": price, "url": url,
             "old_name": old_name, "old_host": OLD_HOST},
        )
    conn.execute(
        sa.text("UPDATE products SET external_url = :shop, updated_at = now() WHERE external_url LIKE :old_host"),
        {"shop": SHOP, "old_host": OLD_HOST},
    )


def downgrade() -> None:
    # Data fix only; the old links never worked, so there is nothing to restore.
    pass
