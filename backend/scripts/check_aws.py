"""Check that your AWS setup works. Run from backend/:  python -m scripts.check_aws

Prints what works, what does not, and the Claude model IDs available to you.
"""

import boto3
from botocore.exceptions import BotoCoreError, ClientError

from app.config import get_settings


def step(name: str, fn):
    try:
        result = fn()
        print(f"[ok]   {name}" + (f": {result}" if result else ""))
        return True
    except (BotoCoreError, ClientError, Exception) as exc:  # noqa: BLE001
        print(f"[FAIL] {name}: {exc}")
        return False


def main() -> None:
    s = get_settings()
    print(f"Region: {s.aws_region}   Bucket: {s.s3_bucket or '(not set)'}\n")
    session = boto3.Session(region_name=s.aws_region)

    step("Credentials", lambda: session.client("sts").get_caller_identity()["Arn"])

    if s.s3_bucket:
        step(
            "S3 bucket reachable",
            lambda: session.client("s3").head_bucket(Bucket=s.s3_bucket) and "yes",
        )
    else:
        print("[skip] S3 bucket: set S3_BUCKET in .env")

    def transcribe_ok() -> str:
        session.client("transcribe").list_transcription_jobs(MaxResults=1)
        return "yes"

    step("Transcribe reachable", transcribe_ok)

    def claude_models() -> str:
        bedrock = session.client("bedrock")
        direct = [
            m["modelId"]
            for m in bedrock.list_foundation_models(byProvider="Anthropic")["modelSummaries"]
        ]
        profiles = [
            p["inferenceProfileId"]
            for p in bedrock.list_inference_profiles()["inferenceProfileSummaries"]
            if "anthropic" in p["inferenceProfileId"]
        ]
        print("\n  Models to put in BEDROCK_MODEL_FAST / BEDROCK_MODEL_SMART")
        print("  (use an inference profile ID if the model needs one):")
        for mid in sorted(profiles) + sorted(direct):
            print(f"    {mid}")
        return f"{len(direct)} models, {len(profiles)} profiles"

    step("Bedrock models", claude_models)


if __name__ == "__main__":
    main()
