#!/usr/bin/env python3
"""Pull Profound Answer Engine Insights reports (v2) with cursor paging. Stdlib only.

Usage:
  PROFOUND_API_KEY=... python3 profound_api.py categories > aeo/profound/categories.json
  PROFOUND_API_KEY=... python3 profound_api.py report visibility --category-id <uuid> \
      --start 2026-11-01 --end 2026-11-28 --metrics visibility_score share_of_voice average_position \
      --group-by model [--filter-json '{...}'] [--assets-json '{...}'] [--scope owned|all] \
      [--max-pages 20] > aeo/profound/visibility-by-model.json
  PROFOUND_API_KEY=... python3 profound_api.py report citations --category-id <uuid> \
      --start 2026-11-01 --end 2026-11-28 --metrics count citation_share [--entity page]
Reports: visibility, citations, sentiment, query-fanouts. Citations rows are domains unless
--entity page or citation_category. Auth header X-API-Key (Enterprise plan).
v2 dates are YYYY-MM-DD in US Eastern time and end_date is inclusive. limit is 1 to 50 per page;
pages follow info.next_cursor. Default limit is 600 requests per hour per key, so the script
waits 6 s between pages and honors Retry-After on HTTP 429 (one retry).
"""
import argparse
import datetime
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

BASE = "https://api.tryprofound.com"
REPORTS = ("visibility", "citations", "sentiment", "query-fanouts")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
PAGE_GAP_SECONDS = 6


def report_path(name):
    if name not in REPORTS:
        raise ValueError(f"report must be one of {', '.join(REPORTS)}")
    return f"/v2/reports/{name}"


def report_body(category_id, start, end, metrics=None, group_by=None, filter_json=None, assets_json=None,
                scope=None, limit=50, entity=None):
    for d in (start, end):
        if not DATE.match(d or ""):
            raise ValueError(f"dates must be YYYY-MM-DD, got {d!r}")
    if start > end:
        raise ValueError("start date must be on or before end date")
    if not 1 <= int(limit) <= 50:
        raise ValueError("limit must be 1 to 50")
    body = {"category_id": category_id, "start_date": start, "end_date": end}
    if metrics:
        body["metrics"] = list(metrics)
    if group_by:
        body["group_by"] = list(group_by)
    body["limit"] = int(limit)
    if filter_json:
        body["filter"] = json.loads(filter_json)
    if assets_json:
        body["assets"] = json.loads(assets_json)
    if scope:
        body["scope"] = scope
    if entity:
        body["entity"] = entity
    return body


def request(method, path, key, body=None, opener=urllib.request.urlopen, timeout=120, retry=True):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method,
                                 headers={"X-API-Key": key, "Content-Type": "application/json"})
    try:
        with opener(req, timeout=timeout) as resp:
            return json.loads(resp.read() or b"null")
    except urllib.error.HTTPError as exc:
        if exc.code == 429 and retry:
            time.sleep(float((exc.headers or {}).get("Retry-After") or 60))
            return request(method, path, key, body, opener, timeout, retry=False)
        raise SystemExit(f"HTTP {exc.code} {path}: {exc.read().decode('utf-8', 'replace')[:500]}")


def paginate(post, body, max_pages=20, gap=PAGE_GAP_SECONDS):
    rows, cursor, pages, info = [], None, 0, {}
    while pages < max_pages:
        page = post(dict(body, cursor=cursor) if cursor else dict(body))
        pages += 1
        info = page.get("info") or {}
        rows.extend(page.get("data") or [])
        cursor = info.get("next_cursor")
        if not cursor:
            break
        time.sleep(gap)
    return rows, {"pages": pages, "total_results": info.get("total_results"), "next_cursor": cursor}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("categories")
    r = sub.add_parser("report")
    r.add_argument("name", choices=REPORTS)
    r.add_argument("--category-id", required=True)
    r.add_argument("--start", required=True)
    r.add_argument("--end", required=True)
    r.add_argument("--metrics", nargs="*")
    r.add_argument("--group-by", nargs="*")
    r.add_argument("--filter-json")
    r.add_argument("--assets-json")
    r.add_argument("--scope", choices=("owned", "all"))
    r.add_argument("--entity", choices=("domain", "page", "citation_category"))
    r.add_argument("--limit", type=int, default=50)
    r.add_argument("--max-pages", type=int, default=20)
    a = ap.parse_args()
    key = os.environ.get("PROFOUND_API_KEY")
    if not key:
        sys.exit("PROFOUND_API_KEY is not set")
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    if a.cmd == "categories":
        print(json.dumps({"fetched_at": now, "data": request("GET", "/v1/org/categories", key)}, indent=2))
        return
    try:
        body = report_body(a.category_id, a.start, a.end, a.metrics, a.group_by, a.filter_json, a.assets_json,
                           a.scope, a.limit, a.entity)
    except (ValueError, json.JSONDecodeError) as exc:
        sys.exit(str(exc))
    path = report_path(a.name)
    rows, info = paginate(lambda b: request("POST", path, key, b), body, a.max_pages)
    meta = {"report": a.name, "body": body, "fetched_at": now, "dates": "US Eastern, end inclusive", **info}
    print(json.dumps({"meta": meta, "rows": rows}, indent=2))
    if info["next_cursor"]:
        print(f"stopped at --max-pages {a.max_pages}; more rows remain", file=sys.stderr)


if __name__ == "__main__":
    main()
