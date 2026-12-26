"""order_items product_id ondelete set null

Revision ID: 99127e4a4a3f
Revises: 4fc1c44fee30
Create Date: 2026-12-26 18:54:02.657524

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '99127e4a4a3f'
down_revision: Union[str, Sequence[str], None] = '4fc1c44fee30'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade():
    op.drop_constraint('order_items_product_id_fkey', 'order_items', type_='foreignkey')
    op.alter_column('order_items', 'product_id', nullable=True)
    op.create_foreign_key(
        'order_items_product_id_fkey', 'order_items', 'products',
        ['product_id'], ['id'], ondelete='SET NULL'
    )

def downgrade():
    op.drop_constraint('order_items_product_id_fkey', 'order_items', type_='foreignkey')
    op.alter_column('order_items', 'product_id', nullable=False)
    op.create_foreign_key(
        'order_items_product_id_fkey', 'order_items', 'products',
        ['product_id'], ['id']
    )
    # ### end Alembic commands ###
