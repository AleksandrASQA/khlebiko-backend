"""drop categories table

Revision ID: 233513d4deec
Revises: 5ee911c38eff
Create Date: 2026-12-24 14:49:02.245352

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '233513d4deec'
down_revision: Union[str, Sequence[str], None] = '5ee911c38eff'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint('products_category_id_fkey', 'products', type_='foreignkey')
    op.drop_column('products', 'category_id')
    op.drop_table('categories')

def downgrade() -> None:
    op.create_table('categories', ...)   # если нужен откат — восстанови структуру
    op.add_column('products', sa.Column('category_id', sa.Integer(), nullable=True))
    op.create_foreign_key('products_category_id_fkey', 'products', 'categories', ['category_id'], ['id'])
