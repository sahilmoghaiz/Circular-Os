"""Task 13: find out which Bedrock models can ACTUALLY be called from eu-west-3.

`aws bedrock list-foundation-models` lists a catalogue; it does not prove you can call a model
in this region (some need an "eu." inference-profile id, some need access/terms accepted).
This script sends one tiny request (max 10 output tokens, a few dozen tokens in total) to each
candidate, trying the plain id and then the eu.-prefixed id, and prints what happened.
Cost: a fraction of a cent for the whole run.

Run from the project root:   python pipeline/genai/probe_models.py
"""
import boto3
from botocore.exceptions import ClientError

REGION, PROFILE = "eu-west-3", "circularos"
CANDIDATES = [
    "amazon.nova-micro-v1:0",
    "amazon.nova-lite-v1:0",
    "amazon.nova-2-lite-v1:0",
    "anthropic.claude-haiku-5-5",
    "anthropic.claude-sonnet-5-5",
    "mistral.mistral-large-2402-v1:0",
    "mistral.pixtral-large-2502-v1:0",
]

client = boto3.Session(profile_name=PROFILE, region_name=REGION).client("bedrock-runtime")
PROMPT = "Reply with the single word: ready"

for model in CANDIDATES:
    for model_id in (model, "eu." + model):
        try:
            r = client.converse(
                modelId=model_id,
                messages=[{"role": "user", "content": [{"text": PROMPT}]}],
                inferenceConfig={"maxTokens": 10, "temperature": 0},
            )
            u = r["usage"]
            text = r["output"]["message"]["content"][0].get("text", "").strip()[:20]
            print(f"OK      {model_id:45s} in={u['inputTokens']} out={u['outputTokens']}  reply={text!r}")
            break                      # plain id worked, no need to try the eu. variant
        except ClientError as e:
            code = e.response["Error"]["Code"]
            msg = e.response["Error"]["Message"].replace("\n", " ")[:110]
            print(f"FAIL    {model_id:45s} {code}: {msg}")
        except Exception as e:         # e.g. unexpected response shape
            print(f"ERROR   {model_id:45s} {type(e).__name__}: {str(e)[:110]}")
