"""Signed Office project and selected-message reads."""
from base64 import b64decode
from dataclasses import dataclass
from hmac import compare_digest, digest
from time import time
import os

from fastapi import HTTPException, Request
from sqlalchemy import Connection, text

from backend.api.office_pm_gateway import IDENTIFIER, canonical, signature, strict_json


@dataclass(frozen=True)
class ReaderPolicy:
    token: str
    key: bytes
    issuer: str
    audience: str
    purpose: str
    permissions: tuple[str, ...]
    max_age: int

    def __post_init__(self) -> None:
        if (len(self.token) < 32 or not self.token.isascii() or len(self.key) < 32
                or self.token.encode() == self.key or not 0 < self.max_age <= 60
                or not self.issuer or not self.audience or not self.purpose or not self.permissions
                or len(set(self.permissions)) != len(self.permissions)):
            raise ValueError("Invalid isolated Office Reader policy")

    def issue(self, db: Connection, *, admin_id: str, project_id: str, message_id: str,
              instruction_id: str, expected_project_revision: int) -> dict[str, str]:
        if not all(IDENTIFIER.fullmatch(value) for value in (admin_id, project_id, message_id, instruction_id)):
            raise HTTPException(422, "INVALID_INPUT")
        authors = current_authors(db, admin_id, project_id, message_id, expected_project_revision)
        now = int(time())
        claims = {
            "iss": self.issuer, "aud": self.audience, "purpose": self.purpose, "sub": admin_id,
            "role": "ADMIN", "project_ids": [project_id], "message_id": message_id,
            "instruction_id": instruction_id, "expected_project_revision": expected_project_revision,
            "permissions": list(self.permissions), "client_authors": authors, "iat": now, "exp": now + self.max_age,
        }
        assertion, signed = signature(claims, self.key)
        # The service credential is provisioned independently to the Agent.
        return {"X-Office-Reader-Assertion": assertion, "X-Office-Reader-Signature": signed}

    def verify(self, db: Connection, request: Request, project_id: str, *, messages: bool) -> tuple[str, list[str]]:
        path = "/api/v1/office/projects/" + project_id + ("/messages" if messages else "")
        if request.method != "GET" or request.url.path != path or request.url.query:
            raise HTTPException(403)
        token = single_header(request, "Authorization")
        assertion = single_header(request, "X-Office-Reader-Assertion")
        signed = single_header(request, "X-Office-Reader-Signature")
        if (not compare_digest(token, "Bearer " + self.token) or len(assertion) > 4096
                or not compare_digest(digest(self.key, assertion.encode("ascii"), "sha256").hex(), signed)):
            raise HTTPException(401)
        try:
            raw = b64decode(assertion + "=" * (-len(assertion) % 4), altchars=b"-_", validate=True)
            claims = strict_json(raw)
            if not isinstance(claims, dict) or raw != canonical(claims) or "=" in assertion:
                raise ValueError("Invalid assertion")
        except (ValueError, UnicodeError, RecursionError):
            raise HTTPException(401) from None

        fixed = {
            "iss": self.issuer, "aud": self.audience, "purpose": self.purpose, "role": "ADMIN",
            "project_ids": [project_id], "permissions": list(self.permissions),
        }
        fields = {"sub", "message_id", "instruction_id", "expected_project_revision", "client_authors", "iat", "exp"}
        if set(claims) != set(fixed) | fields or any(claims[k] != v for k, v in fixed.items()):
            raise HTTPException(403)
        if any(not isinstance(claims[k], str) or not IDENTIFIER.fullmatch(claims[k])
               for k in ("sub", "message_id", "instruction_id")):
            raise HTTPException(401)
        issued, expires = claims["iat"], claims["exp"]
        if not (type(issued) is int and type(expires) is int and issued <= int(time()) < expires
                and 0 < expires - issued <= self.max_age):
            raise HTTPException(401)
        revision = claims["expected_project_revision"]
        if type(revision) is not int or revision < 1:
            raise HTTPException(403)
        authors = current_authors(db, claims["sub"], project_id, claims["message_id"], revision)
        if claims["client_authors"] != authors:
            raise HTTPException(403)
        return claims["message_id"], authors


def configured_reader() -> ReaderPolicy | None:
    if os.getenv("P2_OFFICE_READER_ENABLED") != "1":
        return None
    return ReaderPolicy(
        token=os.getenv("P2_OFFICE_READER_SERVICE_TOKEN", ""),
        key=os.getenv("P2_OFFICE_READER_HMAC_KEY", "").encode(),
        issuer="office-backend", audience=os.getenv("P2_OFFICE_READER_AUDIENCE", ""),
        purpose="office_message_read", permissions=("project:read", "messages:read"), max_age=60,
    )


def single_header(request: Request, name: str) -> str:
    values = request.headers.getlist(name)
    if len(values) != 1 or not values[0].isascii():
        raise HTTPException(401)
    return values[0]


def current_authors(db: Connection, admin_id: str, project_id: str, message_id: str, revision: int) -> list[str]:
    authors = list(db.execute(text("""
        SELECT client.id
        FROM public.project p
        JOIN office.account client ON client.role = 'CLIENT' AND client.client_id = p.client_id
        WHERE p.id = :project AND p.revision = :revision
          AND EXISTS (SELECT 1 FROM office.account WHERE id = :admin AND role = 'ADMIN')
          AND EXISTS (
            SELECT 1 FROM office.message m JOIN office.account author ON author.id = m.author
            WHERE m.project_id = p.id AND m.message_id = :message
              AND author.role = 'CLIENT' AND author.client_id = p.client_id
          )
        ORDER BY client.id
    """), {"project": project_id, "revision": revision, "admin": admin_id, "message": message_id}).scalars())
    if not authors:
        raise HTTPException(403)
    return authors
