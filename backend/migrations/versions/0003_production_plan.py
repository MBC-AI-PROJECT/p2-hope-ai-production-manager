"""Create append-only Production Plan storage."""
from alembic import op
from backend.db.plan_tables import PLAN_TABLES

revision = "0003_production_plan"
down_revision = "0002_project_title"
branch_labels = None
depends_on = None


def upgrade():
    db = op.get_bind()
    for table in PLAN_TABLES:
        table.create(db)
    op.execute("""CREATE FUNCTION p2_plan_append_only() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        RAISE EXCEPTION 'Production Plan records are append-only' USING ERRCODE = '23514';
    END;
    $$""")
    for table in PLAN_TABLES:
        op.execute(f"""CREATE TRIGGER plan_append_only BEFORE UPDATE OR DELETE ON {table.name}
                       FOR EACH ROW EXECUTE FUNCTION p2_plan_append_only()""")


def downgrade():
    db = op.get_bind()
    for table in reversed(PLAN_TABLES):
        table.drop(db)
    op.execute("DROP FUNCTION p2_plan_append_only()")
