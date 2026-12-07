"""Initial BE-02 PostgreSQL schema."""
from pathlib import Path
from alembic import op

revision = "0001_be02"
down_revision = None
branch_labels = None
depends_on = None
HERE = Path(__file__).parent


def upgrade():
    connection = op.get_bind()
    for name in ("0001_tables.sql", "0001_guards.sql"):
        connection.exec_driver_sql(
            (HERE / name).read_text(encoding="utf-8"),
            execution_options={"no_parameters": True}
        )


def downgrade():
    raise RuntimeError("Initial BE-02 migration has no destructive downgrade")
