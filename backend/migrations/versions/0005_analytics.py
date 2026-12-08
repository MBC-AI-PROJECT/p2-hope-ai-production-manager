from alembic import op

from backend.db.analytics_tables import REVISION, metadata

revision = REVISION
down_revision = "0004_reference_items"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("CREATE SCHEMA analytics_data")
    metadata.create_all(op.get_bind())


def downgrade():
    metadata.drop_all(op.get_bind())
    op.execute("DROP SCHEMA analytics_data")
