from secrets import token_urlsafe
from uuid import uuid4

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import text

from backend.api.office_candidate import resolve_pm_context
from scripts.run_office_candidate import candidate


def test_isolated_office_workflow(postgres_enabled):
    passwords = {k: token_urlsafe(24) for k in ("client-a","client-b","admin")}
    with candidate(passwords) as (app, engine):
        prefix = "/api/v1/office"
        csrf = {"X-Office-Request":"1"}
        def post(c, path, data, key=None):
            return c.post(prefix+path, json=data, headers={**csrf,"Idempotency-Key":key or str(uuid4())})
        clients = {name: TestClient(app, raise_server_exceptions=False) for name in passwords}
        a, b, admin = clients.values()
        assert a.get(prefix+"/projects").status_code == 401
        assert post(a,"/login",dict(username="client-a",password="wrong")).status_code == 401
        assert post(a,"/login",dict(username="client-a",password=passwords["client-a"],role="ADMIN")).status_code == 422
        for name,c in clients.items():
            r = post(c,"/login",dict(username=name,password=passwords[name]))
            assert r.status_code == 200
            assert "HttpOnly" in r.headers["set-cookie"]
        assert a.get(prefix+"/inquiries").status_code == 403
        data = {"title":"Synthetic film","body":"Original inquiry"}
        key = str(uuid4())
        assert a.post(prefix+"/inquiries",json=data).status_code == 403
        assert post(admin,"/inquiries",data).status_code == 403
        assert post(a,"/inquiries",dict(data,client_id="OTHER")).status_code == 422
        first = post(a,"/inquiries",data,key)
        assert first.status_code == 201
        receipt = first.json()
        assert post(a,"/inquiries",data,key).json() == receipt
        assert post(a,"/inquiries",dict(data,body="different"),key).status_code == 409
        project = receipt["project_id"]
        path = "/projects/"+project
        assert project in [r["project_id"] for r in a.get(prefix+"/projects").json()["items"]]
        assert project not in [r["project_id"] for r in b.get(prefix+"/projects").json()["items"]]
        for suffix in ("","/messages","/documents"):
            assert b.get(prefix+path+suffix).status_code == 404
        assert post(b,path+"/messages",{"body":"wrong owner"}).status_code == 404
        assert set(a.get(prefix+path).json()) == {"project_id","revision","title","status","requirements"}
        assert a.get(prefix+path+"/documents").json() == {"items":[]}
        msg = a.get(prefix+path+"/messages").json()["items"][0]
        assert msg == admin.get(prefix+"/inquiries").json()["items"][0]
        assert msg["message_id"] == receipt["message_id"] and msg["author"] == "client-a"
        assert msg["body"] == data["body"] and msg["project_revision"] == 1
        assert post(a,path+"/messages",{"body":"follow-up"}).json()["project_id"] == project
        assert admin.get(prefix+path+"/messages").json()["items"][0] == msg
        other_project = post(b, "/inquiries", {"title": "Other project", "body": "Other inquiry"}).json()["project_id"]
        with engine.begin() as db:
            identity = {"id": "admin", "role": "ADMIN"}
            context = resolve_pm_context(db, identity, project, receipt["message_id"], 1)
            assert context.admin_id == "admin"
            assert context.customer_body == data["body"]
            for actor, project_id, revision, status in [
                ({"id": "client-a", "role": "CLIENT"}, project, 1, 403),
                (identity, other_project, 1, 404),
                (identity, project, 0, 409),
            ]:
                with pytest.raises(HTTPException) as error:
                    resolve_pm_context(db, actor, project_id, receipt["message_id"], revision)
                assert error.value.status_code == status
            req = db.execute(text("SELECT requirements_json FROM project WHERE id=:id"),dict(id=project)).scalar_one()
            assert req["budget_krw"] is None and req["shoot_date"] is None
            for author in ("admin", "client-b"):
                db.execute(text("UPDATE office.message SET author = :author WHERE message_id = :message_id"),
                           {"author": author, "message_id": receipt["message_id"]})
                with pytest.raises(HTTPException) as error:
                    resolve_pm_context(db, identity, project, receipt["message_id"], 1)
                assert error.value.status_code == 404
            db.execute(text("UPDATE office.message SET author = 'client-a' WHERE message_id = :message_id"),
                       {"message_id": receipt["message_id"]})
            count = db.exec_driver_sql("SELECT count(*) FROM project").scalar_one()
            db.exec_driver_sql("ALTER TABLE office.message ADD CHECK(body <> 'force rollback')")
        assert post(a,"/inquiries",dict(data,body="force rollback")).status_code == 500
        with engine.begin() as db:
            assert db.exec_driver_sql("SELECT count(*) FROM project").scalar_one() == count
            db.exec_driver_sql("UPDATE office.session SET expires_at=now() WHERE account_id='client-b'")
        assert b.get(prefix+"/session").status_code == 401
        old = a.cookies.get("p2_office_session")
        assert post(a,"/logout",{}).status_code == 200
        a.cookies.set("p2_office_session",old or "")
        assert a.get(prefix+"/projects").status_code == 401
