"""Install the private Office service schema after Analytics approval."""
from alembic import op

revision = "0007_office_service"
down_revision = "0006_analytics_approval"
branch_labels = None
depends_on = None


def upgrade():
    runtime_exists = op.get_bind().exec_driver_sql(
        "SELECT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='p2_office_runtime')"
    ).scalar_one()
    if not runtime_exists:
        raise RuntimeError("Provision p2_office_runtime before Office migration")
    op.get_bind().exec_driver_sql("""
    DO $$ BEGIN
      IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='p2_office_runtime'
                     AND rolcanlogin AND NOT rolsuper AND NOT rolbypassrls
                     AND NOT rolcreaterole AND NOT rolcreatedb AND NOT rolreplication)
         OR EXISTS (SELECT 1 FROM pg_auth_members
                    WHERE member = (SELECT oid FROM pg_roles WHERE rolname='p2_office_runtime'))
         OR current_user = 'p2_office_runtime' THEN
        RAISE EXCEPTION 'Independent Office runtime and maintenance roles are required';
      END IF;
    END $$;
        """)
    op.get_bind().exec_driver_sql("""
    CREATE SCHEMA office;
    REVOKE ALL ON SCHEMA office FROM PUBLIC;
    CREATE TABLE office.account (
      id text PRIMARY KEY,
      role text NOT NULL CHECK (role IN ('CLIENT','ADMIN')),
      client_id text REFERENCES public.client(id),
      salt bytea NOT NULL CHECK (octet_length(salt)=16),
      verifier bytea NOT NULL CHECK (octet_length(verifier)=32),
      CHECK ((role='CLIENT')=(client_id IS NOT NULL))
    );
    CREATE INDEX office_account_client_idx ON office.account(client_id);
    CREATE TABLE office.session (
      digest text PRIMARY KEY CHECK (digest ~ '^[0-9a-f]{64}$'),
      account_id text NOT NULL REFERENCES office.account(id),
      expires_at timestamptz NOT NULL
    );
    CREATE INDEX office_session_account_idx ON office.session(account_id);
    CREATE INDEX office_session_expiry_idx ON office.session(expires_at);
    CREATE TABLE office.message (
      message_id text PRIMARY KEY,
      project_id text NOT NULL REFERENCES public.project(id),
      author text NOT NULL REFERENCES office.account(id),
      body text NOT NULL CHECK (length(body) BETWEEN 1 AND 4000 AND body ~ '[^[:space:]]'),
      created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
      request_key uuid NOT NULL,
      request_hash text NOT NULL CHECK (request_hash ~ '^[0-9a-f]{64}$'),
      UNIQUE(author, request_key)
    );
    CREATE INDEX office_message_project_idx ON office.message(project_id, created_at, message_id);
    ALTER TABLE office.account ENABLE ROW LEVEL SECURITY;
    ALTER TABLE office.session ENABLE ROW LEVEL SECURITY;
    ALTER TABLE office.message ENABLE ROW LEVEL SECURITY;
    """)
    op.get_bind().exec_driver_sql("""
    CREATE POLICY office_runtime_client_read ON public.client
      FOR SELECT TO p2_office_runtime USING (true);
    CREATE POLICY office_runtime_project_read ON public.project
      FOR SELECT TO p2_office_runtime USING (true);
    CREATE POLICY office_runtime_project_insert ON public.project
      FOR INSERT TO p2_office_runtime WITH CHECK (
        status = 'inquiry' AND revision = 1
        AND EXISTS (SELECT 1 FROM public.client c WHERE c.id = project.client_id AND c.synthetic = project.synthetic)
      );
    CREATE POLICY office_runtime_revision_read ON public.alembic_version
      FOR SELECT TO p2_office_runtime USING (true);
    CREATE POLICY office_account_read ON office.account FOR SELECT TO p2_office_runtime USING (true);
    CREATE POLICY office_session_read ON office.session FOR SELECT TO p2_office_runtime USING (true);
    CREATE POLICY office_session_insert ON office.session FOR INSERT TO p2_office_runtime WITH CHECK (true);
    CREATE POLICY office_session_delete ON office.session FOR DELETE TO p2_office_runtime USING (true);
    CREATE POLICY office_message_read ON office.message FOR SELECT TO p2_office_runtime USING (true);
    CREATE POLICY office_message_insert ON office.message FOR INSERT TO p2_office_runtime WITH CHECK (true);
    REVOKE ALL ON ALL TABLES IN SCHEMA office FROM PUBLIC;
    DO $$ DECLARE role_name name; BEGIN
      FOR role_name IN SELECT rolname FROM pg_roles WHERE rolname IN ('anon','authenticated','service_role')
      LOOP
        EXECUTE 'REVOKE ALL ON SCHEMA office FROM ' || quote_ident(role_name);
        EXECUTE 'REVOKE ALL ON ALL TABLES IN SCHEMA office FROM ' || quote_ident(role_name);
      END LOOP;
    END $$;
    GRANT USAGE ON SCHEMA office, public TO p2_office_runtime;
    GRANT SELECT ON office.account TO p2_office_runtime;
    GRANT SELECT, INSERT, DELETE ON office.session TO p2_office_runtime;
    GRANT SELECT, INSERT ON office.message TO p2_office_runtime;
    GRANT SELECT (version_num) ON public.alembic_version TO p2_office_runtime;
    GRANT SELECT (id, synthetic) ON public.client TO p2_office_runtime;
    GRANT SELECT (id, client_id, title, revision, status),
      INSERT (id, client_id, project_family_id, title, status, revision, requirements_json, synthetic)
      ON public.project TO p2_office_runtime;
    """)


def downgrade():
    op.get_bind().exec_driver_sql("""
    LOCK TABLE office.account, office.session, office.message IN ACCESS EXCLUSIVE MODE;
    DO $$ BEGIN
      IF EXISTS (SELECT 1 FROM office.account) OR EXISTS (SELECT 1 FROM office.session)
         OR EXISTS (SELECT 1 FROM office.message) THEN
        RAISE EXCEPTION 'Office data exists. Disable Office and preserve the data';
      END IF;
    END $$;
    DROP POLICY office_runtime_client_read ON public.client;
    DROP POLICY office_runtime_project_read ON public.project;
    DROP POLICY office_runtime_project_insert ON public.project;
    DROP POLICY office_runtime_revision_read ON public.alembic_version;
    DROP TABLE office.message, office.session, office.account;
    DROP SCHEMA office;
    """)
    if op.get_bind().exec_driver_sql(
        "SELECT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='p2_office_runtime')"
    ).scalar_one():
        op.get_bind().exec_driver_sql("""
    REVOKE SELECT (version_num) ON public.alembic_version FROM p2_office_runtime;
    REVOKE SELECT (id, synthetic) ON public.client FROM p2_office_runtime;
    REVOKE SELECT (id, client_id, title, revision, status),
      INSERT (id, client_id, project_family_id, title, status, revision, requirements_json, synthetic)
      ON public.project FROM p2_office_runtime;
    REVOKE USAGE ON SCHEMA public FROM p2_office_runtime;
    """)
