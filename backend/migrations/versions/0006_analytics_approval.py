"""Add immutable Analytics approval evidence and database guards."""
from alembic import op

revision = "0006_analytics_approval"
down_revision = "0005_analytics"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
    DO $$ DECLARE n text; BEGIN
      SELECT conname INTO STRICT n FROM pg_constraint
      WHERE conrelid = 'analytics_data.analysis_batch'::regclass
        AND contype = 'c' AND pg_get_constraintdef(oid) LIKE '%review_status%';
      EXECUTE format('ALTER TABLE analytics_data.analysis_batch DROP CONSTRAINT %I', n);
    END $$;
    ALTER TABLE analytics_data.analysis_batch ADD CONSTRAINT analysis_batch_review_status_check
      CHECK (review_status IN ('review_required','local_reviewed','approved'));
    CREATE TABLE analytics_data.approval_actor (
      db_role name PRIMARY KEY, principal_id text NOT NULL REFERENCES public.principal(id)
    );
    CREATE TABLE analytics_data.analysis_approval (
      batch_id text PRIMARY KEY REFERENCES analytics_data.analysis_batch(batch_id),
      content_hash text NOT NULL CHECK (content_hash ~ '^[0-9a-f]{64}$'),
      approver_id text NOT NULL REFERENCES public.principal(id),
      approved_at timestamptz NOT NULL DEFAULT clock_timestamp(),
      review_result text NOT NULL CHECK (review_result = 'approved'),
      reason text NOT NULL CHECK (length(btrim(reason)) BETWEEN 1 AND 500)
    );
    CREATE FUNCTION analytics_data.guard_batch() RETURNS trigger LANGUAGE plpgsql
      SET search_path = pg_catalog AS $$
    BEGIN
      IF TG_OP = 'INSERT' THEN
        IF NEW.review_status <> 'approved' THEN RETURN NEW; END IF;
      ELSIF TG_OP = 'UPDATE' THEN
        IF OLD.review_status = 'review_required' AND NEW.review_status = 'approved'
           AND (to_jsonb(OLD) - 'review_status') = (to_jsonb(NEW) - 'review_status')
           AND EXISTS (SELECT 1 FROM analytics_data.analysis_approval a
                       WHERE a.batch_id = NEW.batch_id AND a.content_hash = NEW.content_hash)
        THEN RETURN NEW; END IF;
      END IF;
      RAISE EXCEPTION 'Analytics batch mutation denied';
    END $$;
    CREATE FUNCTION analytics_data.guard_metric() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER
      SET search_path = pg_catalog AS $$
    DECLARE state text;
    BEGIN
      IF TG_OP = 'INSERT' THEN
        SELECT review_status INTO state FROM analytics_data.analysis_batch
          WHERE batch_id = NEW.batch_id FOR SHARE;
        IF NOT FOUND OR state IN ('review_required','local_reviewed') THEN RETURN NEW; END IF;
      END IF;
      RAISE EXCEPTION 'Analytics metric mutation denied';
    END $$;
    CREATE FUNCTION analytics_data.guard_approval() RETURNS trigger LANGUAGE plpgsql
      SET search_path = pg_catalog AS $$
    BEGIN
      IF TG_OP = 'INSERT' THEN
        IF EXISTS (SELECT 1 FROM analytics_data.approval_actor a JOIN public.principal p ON p.id = a.principal_id
                   WHERE a.db_role = session_user AND a.principal_id = NEW.approver_id
                     AND p.kind = 'human' AND p.role = 'approver' AND p.active)
           AND EXISTS (SELECT 1 FROM analytics_data.analysis_batch b
                       WHERE b.batch_id = NEW.batch_id AND b.content_hash = NEW.content_hash
                         AND b.review_status = 'review_required' FOR UPDATE)
        THEN NEW.approved_at := clock_timestamp(); RETURN NEW; END IF;
      END IF;
      RAISE EXCEPTION 'Analytics approval denied';
    END $$;
    CREATE TRIGGER guard_batch BEFORE INSERT OR UPDATE OR DELETE ON analytics_data.analysis_batch
      FOR EACH ROW EXECUTE FUNCTION analytics_data.guard_batch();
    CREATE TRIGGER guard_metric BEFORE INSERT OR UPDATE OR DELETE ON analytics_data.analysis_metric
      FOR EACH ROW EXECUTE FUNCTION analytics_data.guard_metric();
    CREATE TRIGGER guard_approval BEFORE INSERT OR UPDATE OR DELETE ON analytics_data.analysis_approval
      FOR EACH ROW EXECUTE FUNCTION analytics_data.guard_approval();
    CREATE FUNCTION analytics_data.require_published_approval() RETURNS trigger LANGUAGE plpgsql
      SET search_path = pg_catalog AS $$
    BEGIN
      IF NOT EXISTS (SELECT 1 FROM analytics_data.analysis_batch b WHERE b.batch_id = NEW.batch_id
                     AND b.content_hash = NEW.content_hash AND b.review_status = 'approved')
      THEN RAISE EXCEPTION 'Analytics approval must publish atomically'; END IF;
      RETURN NULL;
    END $$;
    CREATE CONSTRAINT TRIGGER require_published_approval
      AFTER INSERT ON analytics_data.analysis_approval DEFERRABLE INITIALLY DEFERRED
      FOR EACH ROW EXECUTE FUNCTION analytics_data.require_published_approval();
    REVOKE ALL ON SCHEMA analytics_data FROM PUBLIC;
    REVOKE ALL ON ALL TABLES IN SCHEMA analytics_data FROM PUBLIC;
    DO $$ DECLARE r text; BEGIN
      FOREACH r IN ARRAY ARRAY['anon','authenticated'] LOOP
        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = r) THEN
          EXECUTE format('REVOKE ALL ON SCHEMA analytics_data FROM %I', r);
          EXECUTE format('REVOKE ALL ON ALL TABLES IN SCHEMA analytics_data FROM %I', r);
        END IF;
      END LOOP;
    END $$;
    """)


def downgrade():
    op.execute("""
    DO $$ BEGIN
      IF EXISTS (SELECT 1 FROM analytics_data.analysis_approval) THEN
        RAISE EXCEPTION 'Analytics approvals exist; preserve evidence before recovery';
      END IF;
    END $$;
    DROP TRIGGER guard_batch ON analytics_data.analysis_batch;
    DROP TRIGGER guard_metric ON analytics_data.analysis_metric;
    DROP TRIGGER guard_approval ON analytics_data.analysis_approval;
    DROP TRIGGER require_published_approval ON analytics_data.analysis_approval;
    DROP FUNCTION analytics_data.guard_batch();
    DROP FUNCTION analytics_data.guard_metric();
    DROP FUNCTION analytics_data.guard_approval();
    DROP FUNCTION analytics_data.require_published_approval();
    DROP TABLE analytics_data.analysis_approval, analytics_data.approval_actor;
    ALTER TABLE analytics_data.analysis_batch DROP CONSTRAINT analysis_batch_review_status_check;
    ALTER TABLE analytics_data.analysis_batch ADD CONSTRAINT analysis_batch_review_status_check
      CHECK (review_status IN ('review_required','local_reviewed'));
    """)
