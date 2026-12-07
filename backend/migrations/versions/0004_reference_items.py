"""Add isolated storage for reference items."""
from alembic import op

from backend.db.reference_tables import REFERENCE_REVISION, PREVIOUS_REVISION, SCHEMA, reference_item

revision = REFERENCE_REVISION
down_revision = PREVIOUS_REVISION
branch_labels = None
depends_on = None


def upgrade():
    op.execute(f"CREATE SCHEMA {SCHEMA}")
    reference_item.create(op.get_bind())


def downgrade():
    reference_item.drop(op.get_bind())
    op.execute(f"DROP SCHEMA {SCHEMA}")
