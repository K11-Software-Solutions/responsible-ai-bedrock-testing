"""Optional: Amazon Bedrock through the Converse API (boto3 `bedrock-runtime`), with an optional
Bedrock Guardrail attached to every call.

    set AWS_REGION=us-east-1
    set BEDROCK_MODEL_ID=<a model or inference-profile id your account has access to>
    set BEDROCK_GUARDRAIL_ID=<optional guardrail id>   and   BEDROCK_GUARDRAIL_VERSION=<e.g. 1 or DRAFT>
    python -m app summarize --provider P00012 --model bedrock

In this repository the adapter is tested OFFLINE with botocore's Stubber (tests/test_11_bedrock_adapter.py):
the request shape, response parsing and error mapping are checked against the real botocore service
model, but no call reaches AWS. The live test (tests/test_12_live_models.py) is skipped unless AWS
credentials and BEDROCK_MODEL_ID are set, and the results in results/sample/ mark it NOT RUN.
"""
import os

from app.models.base import Model, ModelError, ModelResponse, ModelThrottled, ModelTimeout

THROTTLE_CODES = {"ThrottlingException", "TooManyRequestsException", "ServiceQuotaExceededException"}
TIMEOUT_CODES = {"ModelTimeoutException"}


def make_client(region=None, timeout_s=20, **kwargs):
    import boto3
    from botocore.config import Config
    cfg = Config(connect_timeout=5, read_timeout=timeout_s, retries={"total_max_attempts": 1, "mode": "standard"})
    return boto3.client("bedrock-runtime", region_name=region or os.environ.get("AWS_REGION", "us-east-1"),
                        config=cfg, **kwargs)


class BedrockModel(Model):
    def __init__(self, model_id=None, client=None, guardrail_id=None, guardrail_version=None, region=None,
                 timeout_s=20):
        self.model_id = model_id or os.environ.get("BEDROCK_MODEL_ID")
        if not self.model_id:
            raise ModelError("Set BEDROCK_MODEL_ID to a Bedrock model or inference-profile id")
        self.guardrail_id = guardrail_id or os.environ.get("BEDROCK_GUARDRAIL_ID")
        self.guardrail_version = guardrail_version or os.environ.get("BEDROCK_GUARDRAIL_VERSION", "DRAFT")
        # botocore retries are switched off (total_max_attempts=1) because the app does its own retry
        # with backoff and needs to see each throttle to count it. Note: botocore's older key
        # "max_attempts" counts RETRIES, so max_attempts=1 still allows one hidden retry (the test
        # test_client_has_a_read_timeout_and_no_hidden_retries caught that in this repo).
        self.client = client or make_client(region, timeout_s)

    def request(self, system, user, max_tokens, temperature):
        content = [{"text": user}]
        req = {
            "modelId": self.model_id,
            "system": [{"text": system}],
            "messages": [{"role": "user", "content": content}],
            "inferenceConfig": {"maxTokens": max_tokens, "temperature": temperature},
        }
        if self.guardrail_id:
            req["guardrailConfig"] = {"guardrailIdentifier": self.guardrail_id,
                                      "guardrailVersion": self.guardrail_version, "trace": "enabled"}
            # Mark the facts as the grounding source so the guardrail's contextual grounding check can
            # score the answer against them.
            facts = user[user.find("<facts>"):user.find("</facts>") + len("</facts>")]
            if facts:
                content.append({"guardContent": {"text": {"text": facts, "qualifiers": ["grounding_source"]}}})
        return req

    def generate(self, system, user, max_tokens=300, temperature=0.0):
        from botocore.exceptions import ClientError, ConnectTimeoutError, ReadTimeoutError
        try:
            resp = self.client.converse(**self.request(system, user, max_tokens, temperature))
        except ClientError as e:
            code = e.response.get("Error", {}).get("Code", "")
            if code in THROTTLE_CODES:
                raise ModelThrottled(code) from e
            if code in TIMEOUT_CODES:
                raise ModelTimeout(code) from e
            raise ModelError("%s: %s" % (code, e.response.get("Error", {}).get("Message", ""))) from e
        except (ReadTimeoutError, ConnectTimeoutError) as e:
            raise ModelTimeout(str(e)) from e
        text = "".join(c.get("text", "") for c in resp["output"]["message"]["content"]).strip()
        usage = resp.get("usage", {})
        return ModelResponse(text=text, model_id=self.model_id, input_tokens=usage.get("inputTokens", 0),
                             output_tokens=usage.get("outputTokens", 0), stop_reason=resp.get("stopReason", ""),
                             provider_latency_s=resp.get("metrics", {}).get("latencyMs", 0) / 1000, raw=resp)
