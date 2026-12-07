"""Local, read-only demonstration of the Seoul Supabase database."""

import argparse
import warnings
from getpass import GetPassWarning, getpass
from html import escape
from pathlib import Path

import psycopg
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel


class Project(BaseModel):
    id: str
    title: str
    status: str


class Snapshot(BaseModel):
    connected: bool
    postgres_version: str
    migration_versions: list[str]
    database_user: str
    project_count: int
    client_count: int
    email_count: int
    rate_count: int
    chunk_count: int
    projects: list[Project]


def create_app(password: str, certificate: Path) -> FastAPI:
    app = FastAPI(title="Supabase Seoul · 읽기 전용 시연", redoc_url=None)

    def snapshot() -> Snapshot:
        try:
            connection = psycopg.connect(
                host="aws-0-ap-northeast-2.pooler.supabase.com",
                port=5432,
                dbname="postgres",
                user="p2_backend.rpttezfaefshyjqcnnnu",
                password=password,
                gssencmode="disable",
                sslmode="verify-full",
                sslrootcert=str(certificate),
                connect_timeout=5,
            )
        except psycopg.Error:
            raise HTTPException(503, "Supabase 연결 실패. 네트워크, 인증서 또는 비밀번호를 확인하세요.") from None

        try:
            with connection:
                connection.read_only = True
                connection.isolation_level = psycopg.IsolationLevel.REPEATABLE_READ
                with connection.cursor() as cursor:
                    cursor.execute("SET LOCAL statement_timeout = '5s'")
                    cursor.execute("""
                        SELECT current_setting('server_version'), current_user,
                               (SELECT count(*) FROM public.project WHERE synthetic),
                               (SELECT count(*) FROM public.client WHERE synthetic),
                               (SELECT count(*) FROM public.email WHERE synthetic),
                               (SELECT count(*) FROM public.rate WHERE synthetic),
                               (SELECT count(*) FROM public.chunk AS c
                                JOIN public.source AS s ON s.id = c.source_id
                                WHERE s.synthetic)
                    """)
                    row = cursor.fetchone()
                    if row is None:
                        raise HTTPException(503, "Supabase 조회 결과에 연결 정보가 없습니다.")
                    version, user, projects, clients, emails, rates, chunks = row
                    cursor.execute("SELECT version_num FROM public.alembic_version ORDER BY version_num")
                    migrations = [row[0] for row in cursor]
                    cursor.execute("SELECT id, title, status FROM public.project WHERE synthetic ORDER BY id")
                    return Snapshot(
                        connected=True,
                        postgres_version=version,
                        migration_versions=migrations,
                        database_user=user,
                        project_count=projects,
                        client_count=clients,
                        email_count=emails,
                        rate_count=rates,
                        chunk_count=chunks,
                        projects=[Project(id=id_, title=title, status=status) for id_, title, status in cursor],
                    )
        except (psycopg.errors.UndefinedTable, psycopg.errors.UndefinedColumn):
            raise HTTPException(503, "Supabase 연결은 확인했지만 시연에 필요한 테이블 또는 컬럼이 없습니다.") from None
        except psycopg.Error:
            raise HTTPException(503, "Supabase 조회 실패. 읽기 권한과 데이터베이스 상태를 확인하세요.") from None

    app.get("/api/snapshot", response_model=Snapshot, responses={503: {"description": "연결 또는 조회 실패"}})(snapshot)

    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    def dashboard() -> HTMLResponse:
        try:
            data = snapshot()
        except HTTPException as exc:
            return render_page(f'<p role="alert">{escape(str(exc.detail))}</p>', exc.status_code)

        details = (
            ("연결 상태", "Supabase 연결 및 조회 성공"),
            ("PostgreSQL 버전", data.postgres_version),
            ("Migration 버전", ", ".join(data.migration_versions) or "등록된 버전 없음"),
            ("접속 계정", data.database_user),
            ("프로젝트", data.project_count),
            ("고객사", data.client_count),
            ("이메일", data.email_count),
            ("단가 데이터", data.rate_count),
            ("RAG Chunk", data.chunk_count),
        )
        summary = "".join(f"<div><dt>{label}</dt><dd>{escape(str(value))}</dd></div>" for label, value in details)
        rows = "".join(
            f"<tr><td>{escape(p.id)}</td><td>{escape(p.title)}</td><td>{escape(p.status)}</td></tr>"
            for p in data.projects
        ) or '<tr><td colspan="3">등록된 합성 프로젝트가 없습니다.</td></tr>'
        return render_page(f"""
            <dl>{summary}</dl>
            <h2>합성 프로젝트</h2>
            <table><thead><tr><th>ID</th><th>제목</th><th>상태</th></tr></thead><tbody>{rows}</tbody></table>
        """)

    return app


def render_page(content: str, status: int = 200) -> HTMLResponse:
    return HTMLResponse(f"""<!doctype html>
<html lang="ko">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Supabase Seoul 연결 시연</title>
    <style>
        body {{ font: 16px system-ui, sans-serif; margin: 40px auto; padding: 0 20px; max-width: 960px; color: #17332e; }}
        nav {{ display: flex; gap: 16px; }}
        a {{ color: #085f4b; }}
        dl {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 260px), 1fr)); gap: 12px; }}
        dl div {{ background: #edf6f3; padding: 12px; border-radius: 8px; overflow-wrap: anywhere; }}
        dd {{ margin: 4px 0 0; font-weight: 600; }}
        table {{ width: 100%; border-collapse: collapse; }}
        th, td {{ text-align: left; border-bottom: 1px solid #ceddd8; padding: 10px; overflow-wrap: anywhere; }}
        [role=alert] {{ color: #923325; }}
    </style>
</head>
<body><main>
    <h1>Supabase Seoul 연결 시연</h1>
    <nav><a href="/">새로 조회</a><a href="/docs">Swagger UI</a></nav>
    {content}
</main></body></html>""", status_code=status, headers={"Cache-Control": "no-store"})


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ssl-cert", type=Path, default=Path.home() / ".p2-certificates" / "supabase-p2-seoul.crt")
    args = parser.parse_args()
    if not args.ssl_cert.is_file():
        parser.error("SSL 인증서를 찾을 수 없습니다. --ssl-cert로 경로를 지정하세요.")
    with warnings.catch_warnings():
        warnings.simplefilter("error", GetPassWarning)
        try:
            password = getpass("Supabase 비밀번호: ")
        except (GetPassWarning, EOFError):
            parser.error("비밀번호 입력을 숨길 수 있는 대화형 터미널에서 실행하세요.")
    if not password:
        parser.error("Supabase 비밀번호가 비어 있습니다.")
    uvicorn.run(create_app(password, args.ssl_cert.resolve()), host="127.0.0.1", port=8001)


if __name__ == "__main__":
    main()
