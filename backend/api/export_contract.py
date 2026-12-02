"""Export current OpenAPI and schema-checked expected STEP 04-6 examples."""
import argparse
import json
from pathlib import Path

from backend.api import schemas as read, write_schemas as write
from backend.db.hashing import content_hash
from backend.main import create_app


def examples():
    project = write.CreateProject(title="Synthetic example", client_id="CLI-001", requirements={})
    email = write.CreateEmail(source_message_id="SYNTH-EXAMPLE", subject="Synthetic inquiry",
                              body="Synthetic question", client_id="CLI-001", sender="example@example.invalid")
    requirements = write.UpdateRequirements(expected_revision=1, requirements={"budget_krw": None},
                                           source_email_id="EML-001")
    draft = write.CreateDraft(project_id="PRJ-001", recipients=["example@example.invalid"],
                              subject="Synthetic draft", body="Draft for review")
    draft_identity = dict(target_type="EMAIL", target_id="DRAFT-EXAMPLE", target_version=1)
    rows = (
        ("B02", 201, project, write.ProjectCreated(project_id="PRJ-EXAMPLE", status="inquiry", revision=1)),
        ("B05", 201, email, write.EmailCreated(email_id="EML-EXAMPLE", project_id="PRJ-EXAMPLE")),
        ("B07", 200, requirements, read.Project(
            project_id="PRJ-001", client_id="CLI-001", project_family_id="DEV-FAM-001",
            title="Synthetic project", status="inquiry", revision=2, synthetic=True,
            requirements=read.Requirements(**dict.fromkeys(
                key for key in read.Requirements.model_fields if key != "missing_fields"),
                missing_fields=[key for key in read.Requirements.model_fields if key != "missing_fields"]))),
        ("B08", 201, draft, write.DraftCreated(document_version_id="DOC-EXAMPLE", **draft_identity,
            content_hash=content_hash(dict(draft_identity, project_id=draft.project_id,
                                           payload=draft.model_dump(mode="json"))), status="draft")),
    )
    return {operation: {"status": status, "request": request.model_dump(mode="json", exclude_unset=True),
                        "response": read.Success(data=response, meta=read.Meta(
                            request_id="req_example")).model_dump(mode="json")}
            for operation, status, request, response in rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    target = parser.parse_args().directory
    target.mkdir(parents=True, exist_ok=True)
    for filename, payload in (("openapi.json", create_app().openapi()),
                              ("be03-write-expected.json", {"evidence": "EXPECTED", "examples": examples()})):
        (target / filename).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
