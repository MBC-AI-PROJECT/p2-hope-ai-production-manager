"""Allow Office runtime to read project requirements."""

from alembic import op

revision = "0008_office_requirements_read"
down_revision = "0007_office_service"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        GRANT SELECT (requirements_json)
        ON public.project
        TO p2_office_runtime;
    """)


def downgrade():
    op.execute("""
        REVOKE SELECT (requirements_json)
        ON public.project
        FROM p2_office_runtime;
    """)