#!/usr/bin/env python3
"""OPTIONAL AWS LAB (NOT RUN in this repository): create the Bedrock Guardrail from guardrail_config.json.

This creates a real resource in your AWS account. Guardrail evaluations are billed per text unit; check
the Amazon Bedrock pricing page first, and delete the guardrail when you are done (--delete ID).

    python bedrock/create_guardrail.py --dry-run          # validate the config offline, no AWS call
    python bedrock/create_guardrail.py                    # create it (needs AWS credentials)
    python bedrock/create_guardrail.py --delete <id>      # clean up
"""
import argparse
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def load_config():
    with open(os.path.join(HERE, "guardrail_config.json"), encoding="utf-8") as f:
        return json.load(f)


def validate_offline(params):
    """Check the parameters against botocore's own CreateGuardrail model. No network, no credentials."""
    import botocore.session
    from botocore.validate import ParamValidator
    model = botocore.session.get_session().get_service_model("bedrock")
    report = ParamValidator().validate(params, model.operation_model("CreateGuardrail").input_shape)
    return report.generate_report()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--delete")
    ap.add_argument("--region", default=os.environ.get("AWS_REGION", "us-east-1"))
    a = ap.parse_args()
    params = load_config()
    errors = validate_offline(params)
    if errors:
        raise SystemExit("Config does not match the CreateGuardrail API:\n" + errors)
    if a.dry_run:
        print("guardrail_config.json is valid for CreateGuardrail (checked offline against botocore).")
        return
    import boto3
    client = boto3.client("bedrock", region_name=a.region)
    if a.delete:
        client.delete_guardrail(guardrailIdentifier=a.delete)
        print("Deleted guardrail", a.delete)
        return
    r = client.create_guardrail(**params)
    v = client.create_guardrail_version(guardrailIdentifier=r["guardrailId"], description="lab version")
    print("Created guardrail %s version %s" % (r["guardrailId"], v["version"]))
    print("set BEDROCK_GUARDRAIL_ID=%s\nset BEDROCK_GUARDRAIL_VERSION=%s" % (r["guardrailId"], v["version"]))


if __name__ == "__main__":
    main()
