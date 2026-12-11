"""Isolated office candidate. Mounted only by the disposable cluster launcher."""
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from hashlib import pbkdf2_hmac, sha256
from hmac import compare_digest
from pathlib import Path
from secrets import token_bytes, token_urlsafe
from typing import Literal, TYPE_CHECKING
import os
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.exception_handlers import http_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, SecretStr
from sqlalchemy import Connection, text

from backend.api.write_schemas import RequirementsInput
from backend.api.write_service import REQUIREMENT_KEYS, new_project, requirements
from backend.db.connection import TEST
from backend.db.hashing import content_hash


if TYPE_CHECKING:
    from backend.api.office_pm_gateway import PMGateway
    from backend.api.office_pm_reader import ReaderPolicy


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Login(Input):
    username: str = Field(min_length=1, max_length=80)
    password: SecretStr = Field(min_length=1, max_length=256)


class Reply(Input):
    body: str = Field(min_length=1, max_length=4000, pattern=r"\S")


class Inquiry(Reply):
    title: str = Field(min_length=1, max_length=160, pattern=r"\S")
    shoot_date: date | None = None
    budget_krw: int | None = Field(default=None, strict=True, ge=0, le=9_000_000_000_000)


def verifier(password, salt):
    return pbkdf2_hmac("sha256", password.encode(), salt, 600_000)


def register(db, username, role, client_id, password):
    salt = token_bytes(16)
    db.execute(text("INSERT INTO office.account VALUES (:id,:role,:client,:salt,:hash)"),
               dict(id=username, role=role, client=client_id, salt=salt, hash=verifier(password, salt)))


def isolated(db, directory, port):
    name, host, actual, pgdata = db.exec_driver_sql(
        "SELECT current_database(),host(inet_server_addr()),inet_server_port(),current_setting('data_directory')").one()
    if (name, host, actual) != (TEST, "127.0.0.1", port) or port == 5432 or Path(pgdata).resolve() != directory.resolve():
        raise RuntimeError("Office requires its disposable PostgreSQL cluster")


def require_admin(user: Mapping[str, object]) -> None:
    if user["role"] != "ADMIN":
        raise HTTPException(403)


@dataclass(frozen=True)
class PMContext:
    admin_id: str
    project_id: str
    message_id: str
    project_revision: int
    customer_body: str


def resolve_pm_context(
    db: Connection,
    user: Mapping[str, object],
    project_id: str,
    message_id: str,
    expected_project_revision: int,
) -> PMContext:
    """Resolve IDs using an authenticated Office session before dispatch.

    The future dispatch handler owns idempotency, scoped to the authenticated
    admin and a digest of the instruction, project, message, and revision.
    Replays must not send a second command.
    """
    require_admin(user)
    row = db.execute(text("""
        SELECT p.revision, m.body
        FROM public.project AS p
        JOIN office.message AS m ON m.project_id = p.id
        JOIN office.account AS author ON author.id = m.author
            AND author.role = 'CLIENT' AND author.client_id = p.client_id
        WHERE p.id = :project_id AND m.message_id = :message_id
    """), {"project_id": project_id, "message_id": message_id}).one_or_none()
    if row is None:
        raise HTTPException(404)
    if row.revision != expected_project_revision:
        raise HTTPException(409)
    return PMContext(str(user["id"]), project_id, message_id, row.revision, row.body)


def office_app(engine, directory, port, *, gateway: "PMGateway | None" = None,
               reader: "ReaderPolicy | None" = None):
    if engine.url.host != "127.0.0.1" or engine.url.database != TEST or engine.url.port != port:
        raise RuntimeError("Unexpected office target")
    frontend_port = os.getenv("P2_OFFICE_FRONTEND_PORT", "5174")
    if frontend_port not in {"5174", "5175"}:
        raise ValueError("Unsupported Office frontend port")
    office_origins = {None, f"http://127.0.0.1:{frontend_port}", f"http://localhost:{frontend_port}"}
    return _office_app(engine, lambda db: isolated(db, directory, port), office_origins,
                       secure=False, gateway=gateway, reader=reader)


def _office_app(engine, verify_connection, office_origins, *, secure, gateway=None, reader=None, lifespan=None):
    app = FastAPI(title="Office", docs_url=None, redoc_url=None, lifespan=lifespan)
    router = APIRouter(prefix="/api/v1/office")
    cookie = "p2_office_session"
    if gateway is None and os.getenv("P2_OFFICE_PM_ENABLED") == "1":
        from backend.api.office_pm_gateway import configured_gateway
        gateway = configured_gateway()
    if reader is None and os.getenv("P2_OFFICE_READER_ENABLED") == "1":
        from backend.api.office_pm_reader import configured_reader
        reader = configured_reader()

    @app.exception_handler(HTTPException)
    async def office_http_error(request, error):
        if "/pm/" in request.url.path and request.url.path.startswith("/api/v1/office/"):
            return JSONResponse({"error": {"code": error.detail}}, status_code=error.status_code)
        return await http_exception_handler(request, error)

    @app.middleware("http")
    async def boundary(req: Request, call_next):
        if req.url.path.startswith("/api/v1/office/") and req.method != "GET" and (req.headers.get("X-Office-Request") != "1" or
                req.headers.get("origin") not in office_origins):
            return JSONResponse({"detail": "Forbidden"}, status_code=403)
        response = await call_next(req)
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(RequestValidationError)
    async def invalid(_req, _exc):
        return JSONResponse({"detail": "Invalid input"}, status_code=422)

    def connection():
        with engine.begin() as db:
            verify_connection(db)
            yield db

    def actor(req: Request, db=Depends(connection, scope="function")):
        digest = sha256(req.cookies.get(cookie, "").encode()).hexdigest()
        user = db.execute(text("""SELECT a.id,a.role,a.client_id FROM office.session s JOIN office.account a
            ON a.id=s.account_id WHERE s.digest=:digest
            AND s.expires_at = TIMESTAMPTZ 'infinity'"""),
            dict(digest=digest)).mappings().first()
        if not user:
            raise HTTPException(401)
        return user

    @router.post("/login")
    def login(data: Login, response: Response, req: Request, db=Depends(connection, scope="function")):
        row = db.execute(text("SELECT * FROM office.account WHERE id=:id"), dict(id=data.username)).mappings().first()
        check = verifier(data.password.get_secret_value(), bytes(row["salt"]) if row else bytes(16))
        if not row or not compare_digest(check, bytes(row["verifier"])):
            raise HTTPException(401)
        old = sha256(req.cookies.get(cookie, "").encode()).hexdigest()
        db.execute(text("DELETE FROM office.session WHERE digest=:old"), dict(old=old))
        token = token_urlsafe(32)
        db.execute(text("INSERT INTO office.session (digest, account_id, expires_at) VALUES (:digest, :id, TIMESTAMPTZ 'infinity')"),
                   dict(digest=sha256(token.encode()).hexdigest(), id=row["id"]))
        response.set_cookie(cookie, token, httponly=True, samesite="strict", secure=secure, path="/api/v1/office")
        return {"role": row["role"]}

    @router.get("/session")
    def session(user=Depends(actor)):
        return {"role": user["role"]}

    @router.post("/logout")
    def logout(req: Request, response: Response, db=Depends(connection, scope="function")):
        db.execute(text("DELETE FROM office.session WHERE digest=:digest"),
                   dict(digest=sha256(req.cookies.get(cookie, "").encode()).hexdigest()))
        response.delete_cookie(cookie, path="/api/v1/office", secure=secure, httponly=True, samesite="strict")
        return {"logged_out": True}

    def owned_project(db, user, key):
        row = db.execute(text("""
            SELECT id AS project_id,
                   title,
                   revision,
                   status,
                   requirements_json AS requirements
            FROM public.project
            WHERE id=:key AND (client_id=:client OR :admin)
        """), dict(
            key=key,
            client=user["client_id"],
            admin=user["role"] == "ADMIN"
        )).mappings().first()

        if not row:
            raise HTTPException(404)

        stored = row["requirements"]
        if not isinstance(stored, dict):
            raise HTTPException(500, "Invalid stored project requirements")
        fields = {key: stored.get(key) for key in REQUIREMENT_KEYS}
        return {**row, "requirements": {**fields, "missing_fields": [
            key for key, value in fields.items() if value is None
        ]}}

    @router.get("/projects")
    def projects(user=Depends(actor), db=Depends(connection, scope="function")):
        return {"items": db.execute(text("""SELECT id AS project_id,title,revision,status FROM public.project
            WHERE client_id=:client OR :admin ORDER BY id"""),
            dict(client=user["client_id"], admin=user["role"] == "ADMIN")).mappings().all()}

    def project_read(request: Request, project_id: str, *, include_messages: bool):
        delegated = any(name in request.headers for name in
                        ("X-Office-Reader-Assertion", "X-Office-Reader-Signature"))
        with engine.connect() as raw:
            db = raw.execution_options(isolation_level="REPEATABLE READ") if delegated else raw
            with db.begin():
                if delegated:
                    if reader is None:
                        raise HTTPException(401)
                    db.exec_driver_sql("SET TRANSACTION READ ONLY")
                verify_connection(db)
                if delegated and reader is not None:
                    message_id, authors = reader.verify(db, request, project_id, messages=include_messages)
                    if include_messages:
                        rows = messages(db, project_id, message_id=message_id)
                        if len(rows) != 1 or rows[0]["author"] not in authors:
                            raise HTTPException(403)
                        return {"items": rows}
                    return owned_project(db, {"role": "ADMIN", "client_id": None}, project_id)
                user = actor(request, db)
                project = owned_project(db, user, project_id)
                return {"items": messages(db, project_id)} if include_messages else project

    @router.get("/projects/{project_id}")
    def detail(project_id: str, request: Request):
        return project_read(request, project_id, include_messages=False)

    @router.get("/projects/{project_id}/documents")
    def documents(project_id: str, user=Depends(actor), db=Depends(connection, scope="function")):
        owned_project(db, user, project_id)
        # No approved recipient/version publication ledger exists yet.
        return {"items": []}

    columns = "m.message_id,m.project_id,m.author,m.created_at,m.body,p.revision AS project_revision"

    def messages(db, project_id=None, *, message_id=None):
        query = f"SELECT {columns} FROM office.message m JOIN public.project p ON p.id=m.project_id"
        if project_id is not None:
            query += " WHERE m.project_id=:project"
        if message_id is not None:
            query += " AND m.message_id=:message"
        return db.execute(text(query + " ORDER BY m.created_at,m.message_id"),
                          dict(project=project_id, message=message_id)).mappings().all()

    @router.get("/projects/{project_id}/messages")
    def conversation(project_id: str, request: Request):
        return project_read(request, project_id, include_messages=True)

    @router.get("/inquiries")
    def inbox(user=Depends(actor), db=Depends(connection, scope="function")):
        require_admin(user)
        return {"items": messages(db)}

    def store(db, user, key, data: Inquiry | Reply, project_id=None):
        if user["role"] != "CLIENT":
            raise HTTPException(403)
        params = dict(author=user["id"], key=key, digest=content_hash(
            {"project": project_id, "input": data.model_dump(mode="json")}))
        if secure:
            db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended('office:' || :author, 0))"), params)
        else:
            db.execute(text("SELECT id FROM office.account WHERE id=:author FOR UPDATE"), params)
        prior = db.execute(text("SELECT message_id,project_id,request_hash FROM office.message "
                                "WHERE author=:author AND request_key=:key"), params).mappings().first()
        if prior:
            if prior["request_hash"] != params["digest"]:
                raise HTTPException(409)
            return {"message_id": prior["message_id"], "project_id": prior["project_id"]}
        if isinstance(data, Inquiry):
            fields = requirements(RequirementsInput(shoot_date=data.shoot_date, budget_krw=data.budget_krw))
            project_id = new_project(db, data.title, user["client_id"], fields, office_hosted=secure)
        else:
            owned_project(db, user, project_id)
        message_id = "MSG-" + uuid4().hex
        db.execute(text("""INSERT INTO office.message(message_id,project_id,author,body,request_key,request_hash)
            VALUES(:msg,:project,:author,:body,:key,:digest)"""),
            dict(params, msg=message_id, project=project_id, body=data.body))
        return {"message_id": message_id, "project_id": project_id}

    @router.post("/inquiries", status_code=201)
    def inquiry(data: Inquiry, idempotency_key: UUID = Header(), user=Depends(actor),
                db=Depends(connection, scope="function")):
        return store(db, user, idempotency_key, data)

    @router.post("/projects/{project_id}/messages", status_code=201)
    def reply(project_id: str, data: Reply, idempotency_key: UUID = Header(), user=Depends(actor),
              db=Depends(connection, scope="function")):
        return store(db, user, idempotency_key, data, project_id)

    if gateway is not None:
        from backend.api.office_pm_gateway import Command

        class PMInput(Input):
            project_id: str = Field(min_length=1, max_length=128)
            message_id: str = Field(min_length=1, max_length=128)
            expected_project_revision: int = Field(strict=True, ge=1)
            command: str = Field(strict=True, min_length=1, max_length=500)

        pm = gateway

        @router.post("/pm/commands", status_code=202)
        def pm_submit(data: PMInput, request: Request, user=Depends(actor),
                      db=Depends(connection, scope="function")):
            require_admin(user)
            keys = request.headers.getlist("Idempotency-Key")
            if len(keys) != 1:
                raise HTTPException(422, "INVALID_IDEMPOTENCY_KEY")
            ctx = resolve_pm_context(db, user, data.project_id, data.message_id, data.expected_project_revision)
            def issue_reader(instruction_id: str) -> dict[str, str]:
                assert reader is not None
                return reader.issue(db, admin_id=ctx.admin_id, project_id=ctx.project_id, message_id=ctx.message_id,
                                    instruction_id=instruction_id, expected_project_revision=ctx.project_revision)

            return pm.submit(Command(ctx.admin_id, ctx.project_id, ctx.message_id, ctx.project_revision,
                                     data.command), keys[0], issue_reader if reader is not None else None)

        @router.get("/projects/{project_id}/pm/runs/{run_id}")
        def pm_poll(project_id: str, run_id: str, user=Depends(actor), db=Depends(connection, scope="function")):
            require_admin(user)
            command, instruction_id = pm.owned_run(user["id"], project_id, run_id)
            resolve_pm_context(db, user, project_id, command.message_id, command.project_revision)
            return pm.poll(command, instruction_id, run_id)

    app.include_router(router)
    return app
