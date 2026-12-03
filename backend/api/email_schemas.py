"""Candidate request and response models for B10 and B11."""
from typing import Literal

from pydantic import BaseModel

from backend.api.approval_schemas import ValidateDocument
from backend.api.history_schemas import Hash
from backend.api.schemas import Identifier
from backend.api.write_schemas import Body, DraftRecipients, Input, Revision, Title


class ReviseEmailDraft(Input):
    expected_target_version: Revision
    recipients: DraftRecipients
    subject: Title
    body: Body
    related_estimate_document_id: Identifier | None = None


class EmailVersionCreated(BaseModel):
    document_version_id: Identifier
    target_type: Literal["EMAIL"]
    target_id: Identifier
    target_version: Revision
    content_hash: Hash
    status: Literal["draft"]


class SimulateEmailSend(ValidateDocument):
    approval_id: Identifier


class EmailSendSimulated(BaseModel):
    send_record_id: Identifier
    mode: Literal["demo"]
    status: Literal["simulated_sent"]
