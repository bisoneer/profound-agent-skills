---
name: profound
description: "Use when pulling Profound AI visibility or citation data."
license: MIT
compatibility: A Profound Enterprise API key in PROFOUND_API_KEY; Python 3 (standard library); web access.
metadata:
  author: Justin Brock (jbrck)
  version: 0.2.2
  tags: aeo, profound, ai-visibility, citations, share-of-voice, api, mcp
  related_skills: ai-answer-audit, search-program, brand-facts, ai-crawler-access
---

# Profound

**In plain terms:** Pulls reports from Profound, a paid service that asks AI assistants a fixed set of questions on a schedule and tracks how often they mention and recommend your brand.

Pulls Profound's Answer Engine Insights reports: visibility score, share of voice, average position, citations, sentiment, and query fan-outs. Profound runs its own prompt panel across AI engines, so its numbers are a vendor's sampled measurement, not a rank. Report them next to `ai-answer-audit` results and never merge the two.

## When to Use
- "What's our AI visibility in Profound", "who gets cited for our category", "visibility by model"
- Monthly AEO reporting in `search-program` when the client has Profound

Don't use for: your own sampled answers (`ai-answer-audit`), AI bot access and logs (`ai-crawler-access`).

## Prerequisites
- The Profound REST API and MCP server are on the Enterprise plan [S:profound-api-intro] [S:profound-mcp].
- Each API key is a personal token created in Settings, Account, Profound API. It is shown once and can have an expiry date. Requests are attributed to the key's owner and reach only organizations that user belongs to; a user limited to some categories gets `403` for the others [S:profound-api-auth]. The user puts it in `PROFOUND_API_KEY`; never write it to a file or a message.
- API basics: base URL `https://api.tryprofound.com`, `X-API-Key` header, 600 requests an hour per key by default, `X-RateLimit-*` headers on every response, and HTTP 429 with `Retry-After` when over [S:profound-api-intro].
- MCP: hosted at `https://mcp.tryprofound.com/mcp`; OAuth 2.1 is recommended, and a Bearer API key works for service setups [S:profound-mcp] [S:profound-mcp-auth]. Its tools can also create, disable, and delete prompts, run Workflows, and write documents [S:profound-mcp]. Connect it only with the user's approval, have the agent ask before every tool call that writes or spends, and never change prompts or Workflows without the user approving that change in chat.

## How Profound counts
- Answer Engine Insights reports need a `category_id` plus `start_date` and `end_date` [S:profound-api-intro]. Category, model, region, persona, and asset ids come from the `/v1/org/*` endpoints; v2 accepts names or UUIDs in filters [S:profound-reports-v2].
- v2 dates are `YYYY-MM-DD` in US Eastern time, and `end_date` is inclusive; v1 `end_date` is exclusive [S:profound-reports-v2] [S:profound-date-ranges].
- Visibility metrics: `visibility_score` is the share of answers the asset appeared in, `share_of_voice` is its share of all mentions, `average_position` is its average rank when mentioned, lower is better [S:profound-visibility-v2].
- Citation metrics: `count` is raw citations; `citation_share` is averaged per AI model, so it does not sort in step with `count` [S:profound-citations-v2]. Formulas: [S:profound-metrics].
- Past numbers change. Answers are stored once, but topics, tags, and brands are applied from the current configuration on every request, so editing the setup changes history [S:profound-past-numbers]. Save every pull with its fetch date, and log configuration changes in the engagement notes.

## How to Run
Set `S` to this skill's `scripts` folder and run these from the engagement folder in a shell.

| Command | Does |
|---|---|
| `python3 $S/profound_api.py categories > aeo/profound/categories.json` | Categories and their ids |
| `python3 $S/profound_api.py report visibility --category-id <id> --start 2026-11-01 --end 2026-11-28 --metrics visibility_score share_of_voice average_position --scope owned > aeo/profound/visibility.json` | Headline visibility for owned assets |
| `python3 $S/profound_api.py report visibility --category-id <id> --start ... --end ... --metrics visibility_score --group-by model > aeo/profound/visibility-by-model.json` | Visibility per AI model |
| `python3 $S/profound_api.py report citations --category-id <id> --start ... --end ... --metrics count citation_share > aeo/profound/citations-domains.json` | Most cited domains (the default entity) |
| `python3 $S/profound_api.py report citations --category-id <id> --start ... --end ... --metrics count citation_share first_cited_at --entity page > aeo/profound/citations-pages.json` | Most cited pages |

The script pages with `info.next_cursor`, 50 rows a page, 6 seconds apart, and stops at `--max-pages` (default 20).

## Procedure
1. **Category.** Run `categories`; confirm with the user which category and which assets are theirs. Done when both are in the engagement notes.
2. **Headline.** Visibility for owned assets over the last 28 days and the 28 days before. Done when both files exist.
3. **By model.** `--group-by model`. Read gaps per engine against `ai-answer-audit` and `ai-crawler-access` findings: an engine where the brand is missing and its crawler is blocked is an access problem first.
4. **Citations.** Pull domains, then pages (`--entity page`). Rows always come most-cited first [S:profound-citations-v2]. Use `citation_category` filters (owned, competition, social, earned media) [S:profound-reports-v2] to build the earned mentions target list in `search-program`.
5. **Report.** Quote Profound numbers with category, date range, scope, and models, labeled "Profound panel". When Profound and your own sampling disagree, show both with their methods.

## Pitfalls
- Visibility picks entities with the `assets` parameter, not `filter`. Filters are a tree at most 3 deep, and `or` or `not` cannot mix prompt fields with entity fields; that returns 422 [S:profound-reports-v2].
- `limit` is 1 to 50 rows per page [S:profound-reports-v2].
- Do not compare windows across a configuration change without saying so [S:profound-past-numbers].
- Read the changelog on every source review; v1 and v2 endpoints coexist [S:profound-changelog] [S:profound-api-intro].

## Verification
- `cd $S && pytest -q` passes.
- Live check with a key: `python3 $S/profound_api.py categories` exits 0 and lists at least one category.

## Sources
- [S:profound-api-intro] [S:profound-api-auth] [S:profound-date-ranges] [S:profound-reports-v2] [S:profound-visibility-v2] [S:profound-citations-v2] [S:profound-metrics] [S:profound-past-numbers] [S:profound-changelog] [S:profound-mcp] [S:profound-mcp-auth]
