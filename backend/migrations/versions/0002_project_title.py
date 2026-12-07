"""Persist project titles and support legacy fixture inserts."""
from alembic import op

revision = "0002_project_title"
down_revision = "0001_be02"
branch_labels = None
depends_on = None


def fallback(prefix=""):
    field = f"{prefix}requirements_json"
    return (f"CASE WHEN jsonb_typeof({field}->'video_type') = 'string' "
            f"AND {field}->>'video_type' ~ '[^[:space:]]' "
            f"THEN btrim({field}->>'video_type') ELSE {prefix}id END")


def upgrade():
    op.execute("ALTER TABLE project ADD COLUMN title TEXT")
    op.execute("UPDATE project SET title = " + fallback())
    op.execute("""CREATE FUNCTION p2_project_default_title() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        IF NEW.title IS NULL THEN
            NEW.title := """ + fallback("NEW.") + """;
        END IF;
        RETURN NEW;
    END;
    $$""")
    op.execute("""CREATE TRIGGER project_default_title BEFORE INSERT ON project
                  FOR EACH ROW EXECUTE FUNCTION p2_project_default_title()""")
    op.execute("ALTER TABLE project ALTER COLUMN title SET NOT NULL")
    op.execute("""ALTER TABLE project ADD CONSTRAINT ck_project_title_nonblank
                  CHECK (title ~ '[^[:space:]]')""")


def downgrade():
    raise RuntimeError("Downgrade would erase canonical project titles; use a reviewed recovery migration")
