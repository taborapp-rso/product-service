"""data: images for the demo products

Images are static files of the frontend (taborapp-frontend/public/images), served at /images/.
Only products without an image are updated, so images set by an administrator are kept.

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-14
"""
import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

IMAGES = {
    "Rodova majica": "/images/majica.png",
    "Taborniška srajca (odrasla, kratek rokav)": "/images/kroj.png",
    "Taborniške veščine – priročnik": "/images/prirocnik.png",
}


def upgrade() -> None:
    conn = op.get_bind()
    for name, url in IMAGES.items():
        conn.execute(
            sa.text(
                "UPDATE products SET image_url = :url, updated_at = now() "
                "WHERE name = :name AND image_url IS NULL"
            ),
            {"url": url, "name": name},
        )


def downgrade() -> None:
    conn = op.get_bind()
    for name, url in IMAGES.items():
        conn.execute(
            sa.text("UPDATE products SET image_url = NULL WHERE name = :name AND image_url = :url"),
            {"url": url, "name": name},
        )
