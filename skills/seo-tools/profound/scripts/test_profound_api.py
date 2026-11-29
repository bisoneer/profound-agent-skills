import io
import json
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import profound_api as p  # noqa: E402


def test_report_body_defaults_and_options():
    body = p.report_body("cat-1", "2026-11-01", "2026-11-28", metrics=["visibility_score", "share_of_voice"],
                         group_by=["model"], filter_json='{"field": "region", "op": "is", "value": "United States"}')
    assert body == {"category_id": "cat-1", "start_date": "2026-11-01", "end_date": "2026-11-28",
                    "metrics": ["visibility_score", "share_of_voice"], "group_by": ["model"], "limit": 50,
                    "filter": {"field": "region", "op": "is", "value": "United States"}}
    cites = p.report_body("cat-1", "2026-11-01", "2026-11-28", metrics=["count"], entity="page", scope="all")
    assert (cites["entity"], cites["scope"]) == ("page", "all")
    minimal = p.report_body("cat-1", "2026-11-01", "2026-11-01")
    assert minimal == {"category_id": "cat-1", "start_date": "2026-11-01", "end_date": "2026-11-01", "limit": 50}


def test_report_body_validation():
    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        p.report_body("c", "2026/11/01", "2026-11-28")
    with pytest.raises(ValueError, match="before"):
        p.report_body("c", "2026-11-28", "2026-11-01")
    with pytest.raises(ValueError, match="limit"):
        p.report_body("c", "2026-11-01", "2026-11-28", limit=51)
    with pytest.raises(ValueError, match="report"):
        p.report_path("bogus")
    assert p.report_path("query-fanouts") == "/v2/reports/query-fanouts"


def test_paginate_follows_cursor_and_stops():
    pages = {None: {"info": {"next_cursor": "c2", "total_results": 3}, "data": [{"r": 1}, {"r": 2}]},
             "c2": {"info": {"next_cursor": None, "total_results": 3}, "data": [{"r": 3}]}}
    sent = []

    def post(body):
        sent.append(body.get("cursor"))
        return pages[body.get("cursor")]
    rows, info = p.paginate(post, {"category_id": "c", "limit": 2}, max_pages=10, gap=0)
    assert rows == [{"r": 1}, {"r": 2}, {"r": 3}] and sent == [None, "c2"]
    assert info == {"pages": 2, "total_results": 3, "next_cursor": None}


def test_paginate_respects_max_pages():
    def post(body):
        return {"info": {"next_cursor": "again", "total_results": 99}, "data": [{"r": 1}]}
    rows, info = p.paginate(post, {"category_id": "c"}, max_pages=3, gap=0)
    assert len(rows) == 3 and info["next_cursor"] == "again" and info["pages"] == 3


class FakeResp(io.BytesIO):
    headers = {}

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def test_request_sends_api_key_header_and_json():
    seen = {}

    def opener(req, timeout):
        seen.update(key=req.get_header("X-api-key"), method=req.get_method(), data=json.loads(req.data))
        return FakeResp(b'{"data": [], "info": {}}')
    out = p.request("POST", "/v2/reports/visibility", "KEY", {"category_id": "c"}, opener=opener)
    assert out == {"data": [], "info": {}}
    assert seen == {"key": "KEY", "method": "POST", "data": {"category_id": "c"}}
