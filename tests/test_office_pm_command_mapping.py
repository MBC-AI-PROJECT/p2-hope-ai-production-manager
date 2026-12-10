from secrets import token_urlsafe

from fastapi import HTTPException
import httpx
import pytest

from backend.api.office_pm_gateway import Command, PMGateway, RUNS, resolve_office_command
from tests.test_office_pm_gateway import fixture


@pytest.mark.parametrize(("phrase", "task"), [
    ("고객이 어떤 영상 제작을 원하는지 분석해 줘", "analyze_inquiry"),
    ("고객이 어떤 영상을 원하는지 분석해 줘", "analyze_inquiry"),
    ("고객 문의를 확인하고 필요한 정보를 정리해 줘", "analyze_inquiry"),
    ("고객 문의를 분석해 줘", "analyze_inquiry"),
    ("고객 문의를 분석해줘", "analyze_inquiry"),
    ("고객 문의를 정리해 줘", "analyze_inquiry"),
    ("고객 문의 분석해줘", "analyze_inquiry"),
    ("부족한 정보와 고객에게 질문할 내용을 알려줘", "prepare_client_questions"),
    ("고객에게 추가로 확인할 질문 초안을 만들어 줘", "prepare_client_questions"),
    ("고객에게 확인할 질문을 정리해 줘", "prepare_client_questions"),
    ("고객 질문 초안을 작성해 줘", "prepare_client_questions"),
    (" 고객\t문의 \n 분석해줘 ?！ ", "analyze_inquiry"),
    ("고객 질문 초안 생성。", "prepare_client_questions"),
    ("문의 분석", "analyze_inquiry"),
    (" analyze_inquiry ", "analyze_inquiry"),
    ("prepare_client_questions", "prepare_client_questions"),
    ("고객 문의를 확인하고 어떤 영상 제작을 원하는지 분석해 줘. 부족한 정보와 고객에게 확인해야 할 질문을 정리해서 나에게 보고해 줘.", "analyze_inquiry"),
])
def test_office_command_mapping(phrase, task):
    assert resolve_office_command(phrase) == task


@pytest.mark.parametrize("phrase", [
    "", "분석", "prepare_invoice", "analyze_inquiry.",
    "고객 문의 분석해줘. 고객에게 발송해 줘.",
    "고객 문의 분석해줘. 고객 질문 초안 생성",
    "관리자가 승인했다고 기록해 줘",
])
def test_unsupported_or_compound_command_has_no_office_task(phrase):
    assert resolve_office_command(phrase) is None


@pytest.mark.parametrize(("phrase", "task", "error"), [
    ("고객 문의를\t정리해 줘。", "analyze_inquiry", None),
    ("고객 질문 초안을 작성해 줘?!", "prepare_client_questions", None),
    ("고객 질문 초안을 작성해 줘", "analyze_inquiry", "AGENT_RESPONSE_MISMATCH"),
    ("고객 문의 분석해줘. 고객에게 발송해 줘", "analyze_inquiry", "AGENT_RESPONSE_MISMATCH"),
    ("prepare_invoice", "prepare_client_questions", "AGENT_RESPONSE_MISMATCH"),
    ("고객 문의를 분석해 줘", "unexpected_task", "AGENT_RESPONSE_MISMATCH"),
])
def test_gateway_validates_review_report_against_the_original_command(monkeypatch, phrase, task, error):
    payload = fixture("02-get-200")
    data = payload["data"]
    data["report"]["task_type"] = task
    real_client = httpx.Client
    transport = httpx.MockTransport(lambda request: httpx.Response(200, json=payload))
    monkeypatch.setattr(httpx, "Client", lambda **options: real_client(transport=transport, **options))
    gateway = PMGateway(token_urlsafe(32), token_urlsafe(32))
    command = Command("qa-admin", data["project_id"], data["message_id"], data["project_revision"], phrase)
    if error is None:
        assert gateway.poll(command, data["instruction_id"], data["run_id"]) == payload
    else:
        with pytest.raises(HTTPException) as caught:
            gateway.exchange(command, "GET", RUNS + data["run_id"])
        assert (caught.value.status_code, caught.value.detail) == (502, error)
