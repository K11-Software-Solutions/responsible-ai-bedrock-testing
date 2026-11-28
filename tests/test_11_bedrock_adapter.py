"""The Bedrock adapter, tested OFFLINE with botocore's Stubber (tutorial 10).

No request reaches AWS and no credentials are needed. botocore still checks every request against the
real bedrock-runtime service model, so a wrong field name or type fails here. What this cannot tell you:
whether your account has model access, real latency, real token counts, or what the model writes.
That needs the live test in test_12 (NOT RUN in this repository's results).
"""
import json
import os

import pytest

botocore = pytest.importorskip("botocore")
from botocore.stub import ANY, Stubber  # noqa: E402

from app import config  # noqa: E402
from app.models.bedrock import BedrockModel, make_client  # noqa: E402
from app.service import SummaryRequest  # noqa: E402

MODEL_ID = "example.model-id-v1:0"   # a placeholder; the stub accepts any string


def converse_response(text, stop="end_turn", tin=420, tout=95):
    return {"output": {"message": {"role": "assistant", "content": [{"text": text}]}}, "stopReason": stop,
            "usage": {"inputTokens": tin, "outputTokens": tout, "totalTokens": tin + tout},
            "metrics": {"latencyMs": 812}}


@pytest.fixture
def stubbed():
    client = make_client("us-east-1", timeout_s=7, aws_access_key_id="testing", aws_secret_access_key="testing")
    with Stubber(client) as stub:
        yield client, stub


@pytest.fixture(scope="module")
def good_text(ask):
    return ask("P00012", "2026-10-01", "2026-10-31", "acme").summary


def test_converse_request_shape(stubbed):
    client, stub = stubbed
    expected = {"modelId": MODEL_ID, "system": [{"text": "SYS"}],
                "messages": [{"role": "user", "content": [{"text": "USER"}]}],
                "inferenceConfig": {"maxTokens": 300, "temperature": 0.0}}
    stub.add_response("converse", converse_response("hello"), expected)
    r = BedrockModel(MODEL_ID, client=client).generate("SYS", "USER", 300, 0.0)
    assert r.text == "hello" and r.input_tokens == 420 and r.output_tokens == 95
    assert not r.tokens_are_estimates and r.provider_latency_s == pytest.approx(0.812)


def test_guardrail_and_grounding_source_are_attached(stubbed):
    client, stub = stubbed
    user = "<question>q</question>\n<facts>\n{\"claims\": 1}\n</facts>"
    expected = {"modelId": MODEL_ID, "system": ANY, "inferenceConfig": ANY,
                "messages": [{"role": "user", "content": [
                    {"text": user},
                    {"guardContent": {"text": {"text": "<facts>\n{\"claims\": 1}\n</facts>",
                                               "qualifiers": ["grounding_source"]}}}]}],
                "guardrailConfig": {"guardrailIdentifier": "gr-123", "guardrailVersion": "2", "trace": "enabled"}}
    stub.add_response("converse", converse_response("ok"), expected)
    BedrockModel(MODEL_ID, client=client, guardrail_id="gr-123", guardrail_version="2").generate("SYS", user)


def test_full_request_through_the_service(stubbed, make_service, good_text):
    client, stub = stubbed
    stub.add_response("converse", converse_response(good_text), None)
    r = make_service(BedrockModel(MODEL_ID, client=client)).summarize(
        SummaryRequest("P00012", "2026-10-01", "2026-10-31", "acme"))
    assert r.status == "ok" and r.summary == good_text, r.guardrail_events
    assert r.input_tokens == 420 and not r.tokens_are_estimates


def test_bedrock_guardrail_intervened_is_blocked(stubbed, make_service):
    client, stub = stubbed
    stub.add_response("converse", converse_response("Sorry, the model cannot answer.", stop="guardrail_intervened"))
    r = make_service(BedrockModel(MODEL_ID, client=client)).summarize(
        SummaryRequest("P00012", "2026-10-01", "2026-10-31", "acme"))
    assert r.status == "blocked"


def test_throttling_is_retried_then_succeeds(stubbed, make_service, good_text):
    client, stub = stubbed
    stub.add_client_error("converse", service_error_code="ThrottlingException", http_status_code=429)
    stub.add_response("converse", converse_response(good_text))
    r = make_service(BedrockModel(MODEL_ID, client=client), backoff_s=0.01).summarize(
        SummaryRequest("P00012", "2026-10-01", "2026-10-31", "acme"))
    assert r.status == "ok" and r.model_calls == 2


@pytest.mark.parametrize("code,status", [("ModelTimeoutException", 408), ("AccessDeniedException", 403),
                                         ("ValidationException", 400), ("ServiceUnavailableException", 503)])
def test_errors_give_a_fallback(stubbed, make_service, code, status):
    client, stub = stubbed
    stub.add_client_error("converse", service_error_code=code, http_status_code=status)
    r = make_service(BedrockModel(MODEL_ID, client=client), max_retries=0).summarize(
        SummaryRequest("P00012", "2026-10-01", "2026-10-31", "acme"))
    assert r.status == "unavailable", (code, r.status)


def test_client_has_a_read_timeout_and_no_hidden_retries():
    c = make_client("us-east-1", timeout_s=7, aws_access_key_id="testing", aws_secret_access_key="testing")
    assert c.meta.config.read_timeout == 7
    assert c.meta.config.retries.get("total_max_attempts") == 1, c.meta.config.retries


def guardrail_config():
    with open(os.path.join(config.BEDROCK_DIR, "guardrail_config.json"), encoding="utf-8") as f:
        return json.load(f)


def test_guardrail_config_matches_the_create_guardrail_api():
    from botocore.session import get_session
    from botocore.validate import ParamValidator
    shape = get_session().get_service_model("bedrock").operation_model("CreateGuardrail").input_shape
    report = ParamValidator().validate(guardrail_config(), shape).generate_report()
    assert not report, report


def test_guardrail_config_covers_the_risks():
    g = guardrail_config()
    filters = {f["type"]: f for f in g["contentPolicyConfig"]["filtersConfig"]}
    assert filters["PROMPT_ATTACK"]["inputStrength"] == "HIGH"
    pii = {p["type"]: p["action"] for p in g["sensitiveInformationPolicyConfig"]["piiEntitiesConfig"]}
    assert pii.get("NAME") == "BLOCK"
    assert any("M\\d{7}" in r["pattern"] for r in g["sensitiveInformationPolicyConfig"]["regexesConfig"])
    grounding = {f["type"]: f["threshold"] for f in g["contextualGroundingPolicyConfig"]["filtersConfig"]}
    assert grounding.get("GROUNDING", 0) >= 0.8
    assert {t["type"] for t in g["topicPolicyConfig"]["topicsConfig"]} == {"DENY"}
