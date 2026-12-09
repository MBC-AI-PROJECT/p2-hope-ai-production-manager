CREATE SCHEMA office;
CREATE TABLE office.account (
 id text PRIMARY KEY, role text NOT NULL CHECK(role IN ('CLIENT','ADMIN')),
 client_id text REFERENCES public.client(id), salt bytea NOT NULL, verifier bytea NOT NULL,
 CHECK((role='CLIENT')=(client_id IS NOT NULL))
);
CREATE TABLE office.session (
 digest text PRIMARY KEY, account_id text NOT NULL REFERENCES office.account(id),
 expires_at timestamptz NOT NULL
);
CREATE TABLE office.message (
 message_id text PRIMARY KEY, project_id text NOT NULL REFERENCES public.project(id),
 author text NOT NULL REFERENCES office.account(id), body text NOT NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(), request_key uuid NOT NULL,
 request_hash text NOT NULL, UNIQUE(author,request_key)
);
