"""B18-B20 request and result schemas."""
from typing import Literal

from pydantic import BaseModel

from backend.api.history_schemas import Hash
from backend.api.schemas import Identifier
from backend.api.write_schemas import Input, Revision, TextField


class ValidateDocument(Input):
    expected_target_version: Revision
    content_hash: Hash


class RequestApproval(Input):
    document_version_id: Identifier
    validation_id: Identifier
    comment: TextField | None = None


class DecideApproval(ValidateDocument):
    decision: Literal["approved", "rejected"]
    comment: TextField


class ValidationIssue(BaseModel):
    code: str


class ValidationResult(BaseModel):
    validation_id: str
    result: Literal["passed", "failed"]
    errors: list[ValidationIssue]


class ApprovalRequested(BaseModel):
    approval_id: str
    approval_status: Literal["pending"]
