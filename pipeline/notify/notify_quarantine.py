"""Send one email per company telling the poster which listings were quarantined and why.

Input : a CSV exported from MySQL Workbench (see 23_notification_export.sql) with columns
        listing_id, company_id, rule_code, reason, offending_value
Output: emails through AWS SES (sandbox: sender and recipients must be verified)

Safe by default: it only PRINTS what it would send. Add --send to really send.

Our synthetic companies have no real email address, so companies are spread over the test
inboxes in pipeline/notify/recipients.local.json (a git-ignored file). The real website will
supply each poster's own address instead.
"""
import argparse
import csv
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).parent
REGION = "eu-west-3"
PROFILE = "circularos"

# Plain-language explanation per rule. {v} is the offending value, {reason} the stored reason text.
MESSAGES = {
    "R01": "A required field is empty: {v}. Please fill it in and resubmit.",
    "R02": "The company ID '{v}' is not registered with us. Please check the ID.",
    "R03": "The quantity must be greater than zero (you entered {v}).",
    "R04": "The posting date ({v}) is in the future. Please correct the date.",
    "R05": "{reason} (you entered {v}).",
    "R06": "{reason} (value: {v}).",
}


def clean(x):
    """Workbench exports NULL as the text NULL (or empty): treat both as 'no value'."""
    x = (x or "").strip()
    return "" if x.upper() == "NULL" else x


def load_rows(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return [{k: clean(v) for k, v in r.items()} for r in csv.DictReader(f)]


def group_by_company(rows):
    """company_id -> {listing_id -> [rows]}; rows with no company go under ''."""
    groups = defaultdict(lambda: defaultdict(list))
    for r in rows:
        groups[r["company_id"]][r["listing_id"]].append(r)
    return groups


def pick_recipient(company_id, recipients, known_companies):
    """Spread companies over the test inboxes. Unknown/missing companies go to inbox 0."""
    m = re.fullmatch(r"C(\d+)", company_id or "")
    if not m or company_id not in known_companies:
        return recipients[0], False
    return recipients[int(m.group(1)) % len(recipients)], True


def build_email(company_id, listings, routed):
    lines = []
    if not routed:
        lines += [f"[TEST ROUTING] These listings could not be matched to a registered company "
                  f"(company id shown: '{company_id or 'missing'}').", ""]
    else:
        lines += [f"[TEST] This message is meant for company {company_id}.", ""]
    n = len(listings)
    lines += [f"{n} of your listings could not be accepted. Please fix and resubmit them.", ""]
    for listing_id, problems in sorted(listings.items()):
        lines.append(f"Listing {listing_id}:")
        for p in problems:
            tpl = MESSAGES.get(p["rule_code"], "{reason} (value: {v}).")
            lines.append("  - " + tpl.format(v=p["offending_value"] or "empty", reason=p["reason"]))
        lines.append("")
    lines.append("CircularOS data quality check")
    who = company_id if routed else "unmatched poster"
    subject = f"CircularOS: {n} listing(s) need attention ({who})"
    return subject, "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv", help="quarantine export from Workbench")
    ap.add_argument("--companies", help="CSV with a company_id column (to detect unknown companies)")
    ap.add_argument("--send", action="store_true", help="really send (default: dry run)")
    ap.add_argument("--limit", type=int, default=5, help="max emails per run (default 5)")
    args = ap.parse_args()

    cfg_path = HERE / "recipients.local.json"
    if not cfg_path.exists():
        sys.exit(f"Missing {cfg_path}. Copy recipients.example.json to recipients.local.json and edit it.")
    cfg = json.loads(cfg_path.read_text())
    sender, recipients = cfg["sender"], cfg["recipients"]

    rows = load_rows(args.csv)
    known = set()
    if args.companies:
        known = {r["company_id"] for r in load_rows(args.companies)}
    else:
        known = {r["company_id"] for r in rows if r["company_id"]}
        print("note: no --companies file given, so unknown companies are not detected")

    groups = group_by_company(rows)
    print(f"{len(rows)} quarantined rows, {sum(len(v) for v in groups.values())} listings, "
          f"{len(groups)} companies/groups -> {len(groups)} emails")

    client = None
    if args.send:
        import boto3  # only needed for real sending
        client = boto3.Session(profile_name=PROFILE, region_name=REGION).client("sesv2")

    sent = 0
    for company_id in sorted(groups):
        if sent >= args.limit:
            print(f"limit of {args.limit} reached; stopping (raise --limit to send more)")
            break
        to, routed = pick_recipient(company_id, recipients, known)
        subject, body = build_email(company_id, groups[company_id], routed)
        print(f"\n--- to {to} | {subject}")
        print(body)
        if client:
            client.send_email(
                FromEmailAddress=sender,
                Destination={"ToAddresses": [to]},
                Content={"Simple": {"Subject": {"Data": subject}, "Body": {"Text": {"Data": body}}}},
            )
            print("SENT")
        sent += 1
    if not args.send:
        print("\n(dry run: nothing was sent. Add --send to send for real.)")


if __name__ == "__main__":
    main()
