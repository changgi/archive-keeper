# Archive Keeper

[한국어](README.md) | **English**

A personal agent built on Deep Agents that reads the mail and notices that arrive against the original records and rules, and prepares the next step: approval requests, schedules, checklists and reply drafts.

Team: **ChanggiChanggi (창기창기)**

![Actual run output](build/shots/cover-en.png)

> **Submission.** This work was prepared as a submission to the 2026 LangChain Personal Agent Hackathon, hosted by LangChain KR and organized by AIFactory.

| Item | Detail |
|---|---|
| Event | [2026 LangChain Personal Agent Hackathon](https://aifactory.space/ko/competitions/9326) (AIFactory 9326) |
| Host / Organiser | Hosted by LangChain KR, organized by AIFactory |
| Task | A personal agent built with LangChain Deep Agents that helps one person with their work |
| Theme | “Can an agent notice what needs to be done without being asked, and prepare a next step that actually helps?” |
| What it does | Judges each arriving event against the original text, the record index and the profile; prepares the next-step documents; stops anything leaving the organisation at an approval gate |
| Deadline | 22 December 2026, 20:00 KST (extended schedule) |

## Overview

Archive Keeper is a personal agent for one person: a records officer who handles contracts, budgets, schedules and external requests in a public institution. Each day it reads the mail, forwarded messages, contest notices and newsletters that arrive, and checks them against the original text, the record index and the user profile to decide whether any action is needed now. When action is needed it writes real deliverables (approval request, schedule with the marked change, submission checklist, reply draft with citations); otherwise it creates nothing and records only the reason. The example uses synthetic data (the fictional Hanbit Archives) and replays seven events from 9 December 2026 in replay mode: 4 produced outputs, 2 stayed silent and 1 reflected a rejected approval.

### Service summary

| Item | Detail |
|---|---|
| Main functions | Day replay, source and evidence lookup, duplicate and materiality checks, budget/deadline/eligibility calculation, outputs, approval gate, run records |
| Input | 7 events, 15 indexed records, 2 user profiles |
| Decision | 16 Deep Agents tools (read 8, calculate 3, write 3, external 2) and rules in `policy.py` |
| Control | `send_email` and `confirm_calendar` run only behind the HumanInTheLoop approval gate. A rejection turns into an alternative output |
| Reproduce | Replay mode (`--mode replay`) rebuilds the same decision path and outputs without any API key |

### Theme

> Can an agent notice what needs to be done without being asked, and prepare a next step that actually helps?

- **Noticing**: event text is compared with earlier decisions (`ledger.json`). Only new information and material changes are handled; duplicates and newsletters stay silent with a recorded reason.
- **Next step**: approval requests, schedules (ICS), checklists and reply drafts, with anything leaving the organisation stopped at the approval gate.

### How each requirement is implemented

| Requirement | Implementation | Page |
|---|---|---|
| User | One records officer. Personalised by limits, lead time, eligibility, interests, tone and approval rules | 7 |
| Input | 7 events for one day and 15 records. Replay mode follows the model responses in `scenarios/` | 3, 6 |
| Decision | Deep Agents calls 16 tools to read the event and evidence; budget, deadline and eligibility are calculated in `policy.py` | 4, 6 |
| Output | Approval request, schedule with marked change and ICS, checklist, reply draft with citations | 5, 8 |
| Control | Sending and calendar confirmation run only after approval. A rejection switches to an alternative output | 8 |
| Records | `ledger.json`, `trace.json` (LangSmith run tree format), `trace.md`, 8 files under `records/` | 8, 9 |

### Results at a glance

| Item | Measured value |
|---|---|
| Day replay | 7 events: action 4, silent 2, rejected 1; 52 tool calls, 60 model calls, 3 approval interrupts, 0 errors |
| Regression tests | 14 passed, 0 failed (pytest, 15 December 2026) |
| Tools | 16 Deep Agents tools (read 8, calculate 3, write 3, external 2) |
| Source records | 15 sample records (contracts, budgets, rules, notices, contests, precedents) |
| Personalisation | Same revised quote: 1,000,000 KRW limit gives an approval request; 3,000,000 KRW gives a purchase order draft |
| Trust label | AI-TFL grade B (lowest E), 6 claims, 3 unmeasured, 3 retracted or held |
| Run records | 8 files under `records/` (replay) + 7 under `records_live/` (live model run, 2026-12-20) |

## Submission materials

- **Description (10 pages)**: [Korean](description.pdf), [English](description.en.pdf)
- **Demo videos (narration and subtitles)**: [Korean demo.mp4](demo.mp4) 2 min 25 s (145.4 s), [English demo.en.mp4](demo.en.mp4) 2 min 17 s (137.2 s). Narration was synthesised sentence by sentence with the product `speech` CLI (Korean `ko-kr-storyteller-9`, English `Aoede`) and subtitles are the narration sentences themselves. Every screen is actual output from replay mode; no live model call (`--mode live`) is included.
- **Run records (8)**: [records/](records) — input text, decision and evidence, tool call summary, output content, final message
- **Live model run records (7)**: [records_live/](records_live) — the same day run with `google_genai:gemini-3.1-pro-preview` (paid Tier 1, thinking_level=low) on 2026-12-20. 90 tool calls, 58 model calls, 0 errors ([build/facts_live.json](build/facts_live.json))
- **Verification**: [eval/](eval) — `claims.json`, `claims.md`, `retracted.md`, `day-summary.md`, `tests.txt`, `replay-result.json`
- **Replay script**: [replay.py](replay.py)
- **Build**: [build/video/narration.json](build/video/narration.json), [build/video/build_video.py](build/video/build_video.py), [build/description.py](build/description.py), [build/shots.py](build/shots.py), [build/make_records.py](build/make_records.py)
- **Sample data**: `data/` — all names, organisations and amounts are fictional (Hanbit Archives)

## Service architecture

Archive Keeper is one Python package with a command-line runner. A single agent created with `create_deep_agent` receives each event and chooses and calls its tools on its own. Numbers such as budget limits, deadlines and eligibility are calculated by `policy.py` rather than by the language model, and the two tools that leave the organisation sit behind the HumanInTheLoop approval gate.

![Service diagram](build/svg/structure-en.svg)

| Component | Role | File |
|---|---|---|
| Agent | Deep Agents assembly, system prompt, `interrupt_on` approval gate | `src/archive_keeper/agent.py` |
| Policy engine | Fingerprints, duplicate and material change checks, limit/deadline/eligibility calculation (no LLM) | `src/archive_keeper/policy.py` |
| 16 tools | Read 8, calculate 3, write 3, external 2 | `src/archive_keeper/tools.py` |
| Runner | Day replay, interrupt and resume, result collection, profile comparison | `runner.py`, `cli.py` |
| State | Atomic storage of thread state, decisions, approvals and sending history (`ledger.json`) | `src/archive_keeper/store.py` |
| Tracing | LangChain callbacks recorded as `trace.json` and `trace.md` in LangSmith run tree format | `src/archive_keeper/trace.py` |
| Data | 2 profiles, 15 records, 7 events, 7 replay scenarios | `data/`, `scenarios/` |

### Processing steps

1. **Receive**: read the seven events for the day in `data/events` in order.
2. **Read the original**: `read_event` reads the text; `check_materiality` checks the thread fingerprint and material change.
3. **Evidence**: `search_archive` finds records; `get_record` reads contracts, budgets, rules and notices.
4. **Calculate**: `check_budget` (limit, increase ratio), `check_deadline` (deadline, lead time), `check_eligibility` (eligibility).
5. **Outputs**: `prepare_approval_doc` writes an approval request; `save_artifact` writes the schedule (ICS), checklist and reply draft as real files.
6. **Approval gate**: `send_email` and `confirm_calendar` stop at an interrupt; approval runs them, rejection produces an alternative output.
7. **Record**: `record_decision` stores the decision and reason; `ledger.json` and `trace.json`/`trace.md` keep the run.

## Use of Deep Agents

Archive Keeper is built with LangChain Deep Agents: `create_deep_agent` supplies the plan, tools, approval gate and checkpointer. The model makes the judgement, while numbers and rules are computed in `policy.py`, and only the two outbound tools are stopped by `interrupt_on`. Every run record in this submission was produced with `--mode replay`: only the model responses are replayed from the scenario files, while tool calls, calculations, the approval gate, outputs and records are all executed by real code.

| Feature | How it is used | Code |
|---|---|---|
| `create_deep_agent` | Agent name `archive-keeper`, system prompt, 16 tools, `interrupt_on`, InMemorySaver checkpointer | `agent.py` |
| Planning | `TodoListMiddleware` creates and updates the to-do list on each run (`write_todos`) | `agent.py` |
| Tools — read 8 | `read_event`, `list_inbox`, `check_materiality`, `search_archive`, `get_record`, `get_profile`, `get_memory_notes`, `read_calendar` | `tools.py` |
| Tools — calculate 3 | `check_budget`, `check_deadline`, `check_eligibility` | `tools.py` |
| Tools — write 3 | `save_artifact`, `prepare_approval_doc`, `record_decision` | `tools.py` |
| Tools — external 2 | `send_email`, `confirm_calendar`. Run only behind the HumanInTheLoop approval gate | `agent.py` |
| HumanInTheLoop | Both external tools are listed in `interrupt_on`. Only approve runs them; reject does not | `agent.py` |
| Tracing | A LangChain callback (TraceRecorder) stores each run in LangSmith run tree format with `id`, `parent_id`, `run_type`, `inputs`, `outputs` and `status`. With `LANGSMITH_API_KEY` the same run is sent to LangSmith | `trace.py` |
| Personalisation | Organisation, role, name, goals and tone in the system prompt come from `data/profile.yaml` | `agent.py`, `profile.py` |

**Actual tool order of one run (run 01, 12 calls)**

```
write_todos → get_profile → read_event → check_materiality → search_archive → get_record(R-1001)
→ get_record(R-1003) → get_record(R-1004) → check_budget → prepare_approval_doc → save_artifact → record_decision
```

Inputs, outputs and times of every call are stored in `outputs/day-2026-12-09/01-evt-1209-001/trace.json`, and the same content is shown as a readable timeline in `trace.md`.

Why no subagents: records work depends on one person's line of reasoning continuing without a break, and the hackathon scoring has no item for the number of subagents or connected channels. The design is therefore one deep agent with 16 tools and deterministic rules. Each tool works on real source files and the ledger state, and leaves a trace on every run.

## A day replayed

This is the result of replaying seven events from 9 December 2026 with `python -m archive_keeper.cli day --now 2026-12-09T12:00:00+09:00`. Each run follows the same order: read the event, collect evidence, calculate rules, write outputs, record. Where no action is needed the agent stays silent and records only the reason. Four events produced outputs, two stayed silent and one reflected a rejected approval.

| # | What arrived | Decision | Result |
|---|---|---|---|
| 1 | Revised quote 1,240,000 KRW (original 890,000) | **Action** | Over the 1,000,000 KRW limit by 240,000, +39.3% → re-approval. Approval request and reply draft; sending held |
| 2 | Same quote mail resent | **Silent** | Same thread, same fingerprint: nothing created, reason recorded |
| 3 | [Forward] Meeting place and time change | **Action** | Checked against confirmed notice R-1006; place changed only. The unconfirmed 15:00 change stays `[to confirm]`. Schedule and ICS |
| 4 | Four contest and training notices | **Action** | Eligibility and deadline filter: checklist for R-1008 only; three excluded with reasons |
| 5 | Request to use training material | **Action** | Draft reply citing R-1010 and precedent R-1011; sent once after approval |
| 6 | External request for training material | **Rejected** | Approval rejected: not sent; approval request and follow-up created |
| 7 | Monthly newsletter | **Silent** | No new information for the work: no intervention |

### Run statistics

| Run | Tool calls | Model calls | Interrupts | Errors | Final action |
|---|---:|---:|---:|---:|---|
| 01 | 12 | 13 | 0 | 0 | handled |
| 02 | 2 | 3 | 0 | 0 | silent |
| 03 | 9 | 10 | 1 | 0 | handled |
| 04 | 13 | 14 | 0 | 0 | handled |
| 05 | 8 | 9 | 1 | 0 | handled |
| 06 | 6 | 8 | 1 | 0 | rejected |
| 07 | 2 | 3 | 0 | 0 | silent |
| **Total** | **52** | **60** | **3** | **0** | **4 / 2 / 1** |

- Both silent cases have a reason stored by `record_decision(decision="silent")`.
- The three approval interrupts (03 calendar confirmation, 05 mail send, 06 mail send) all finished normally after a decision.
- The only sent copy (`.eml`) in `outbox` comes from the approved run 05; run 06's outbox folder is empty.
- All runs completed with zero errors.

## Decision rules

The core question is whether an event is new, the same, or changed. This is not left to the model's improvisation: it is computed by the rules in `policy.py`, whose 14 public functions are pinned by 14 regression tests (15 December 2026, 0 failed).

**1. Content fingerprint** — reply prefixes (Re:, Fwd:) are removed from the subject, and only amounts, dates, places, deadlines and eligibility are extracted and normalised before a SHA-256 fingerprint is made. Values that differ on every resend, such as the message ID and received time, are excluded.

| Two events | Fingerprint | Decision |
|---|---|---|
| evt-1209-001 / evt-1209-002: “revised quote” vs “[resend] revised quote” | same | duplicate — nothing is created |
| Same quote with only the amount changed to 1,400,000 KRW | different | changed — amount change detected, judged again |
| Meeting place changed from Daejeon to Sejong only | different | changed — only the place change is extracted |

**2. Three gates**

| Gate | Rule |
|---|---|
| Duplicate | Same as the thread's last fingerprint, or the same fingerprint was already handled by another route → duplicate |
| Resolved | With `resolved_at` and a recorded digest, resolved only when nothing material changed. Without a digest it is treated as new (fix for issue #1) |
| Material change | Only when one of amount, date, place, deadline or eligibility changed → changed, judged again |

**3. Contest eligibility, deadline and interest filter (evt-1209-004)**

| Contest | Deadline | Eligibility | Result |
|---|---|---|---|
| 2027 National Student Public Records Idea Contest | 15 Dec (6 days) | Students, graduate students | Not recommended — ineligible |
| 2026 Records Management Training Content Contest | 18 Dec (9 days) | Public-sector staff, records specialists | Started — eligible, within 7-day lead time |
| AI Records Organising Idea Contest | 14 Dec (5 days) | Companies, corporations | Not recommended — individuals cannot enter |
| 2027 Public Data Contest | 30 Dec (21 days) | Open | Held — outside lead time |

**4. Amount, deadline and eligibility calculation, and open items**

- `check_budget` computes the difference and ratio between the amount and the baseline, and marks `needs_approval` when the profile's `approval_limit_krw` is exceeded or the increase exceeds 10%.
- `check_deadline` compares days left with the profile's `deadline_lead_days`.
- `check_eligibility` matches contest requirements against the profile's `eligibility`.
- A value that cannot be confirmed is never filled in; it stays as `[to confirm: what, with whom]`, for example the unconfirmed 15:00 change in the schedule note.

The 14 regression tests (`tests/test_policy.py`): subject normalisation, resend fingerprint, amount change fingerprint, resolved without digest, resolved judgment, duplicate judgment, new and changed judgment, limit over and under, increase ratio, deadline and lead time, eligibility gate, record search, follow-up on a handled thread, run outputs exist.

## Personalisation

Personalisation is shown by a change in behaviour, not by wording on a screen. Changing one value in the profile produces a different output for the same revised-quote event. Running `python -m archive_keeper.cli compare` compares two profiles with the same event, the same tools and the same rules; the branch is driven by the actual result of `check_budget`, not by the scenario.

| Profile | Approval limit | `check_budget` result | Action | Output |
|---|---|---|---|---|
| A — default (`data/profile.yaml`) | 1,000,000 KRW | 240,000 over · needs_approval | Write approval request | `artifacts/결재요청_…md` |
| B — delegated limit 3,000,000 (`data/profile_limit300.yaml`) | 3,000,000 KRW | Within limit | Write purchase order draft | `drafts/발주요청초안_한빛인쇄.md` |

![Profile comparison output](build/shots/compare-en.png)

| Profile field | Example value | What changes |
|---|---|---|
| `approval_limit_krw` | 1,000,000 | Approval request vs purchase order draft (verified by 2 run records) |
| `deadline_lead_days` | 7 | Start a contest now or look again next week (verified by tests) |
| `eligibility` | Public-sector staff, individual, adult, records specialist | Whether an ineligible contest is recommended |
| `interests` | Records training, public data, old documents, digital archives | Order in which four notices are reviewed |
| `tone` | Concise official style, polite, cited | Tone of the reply draft |
| `never_without_approval` | External mail, calendar confirmation or change notice, spending or contract change | Actions held at the approval gate |
| Personal note `data/notes/2026-12.md` | “External sending goes draft → approval → send” | Follows the same order as earlier decisions |

Of these, the approval limit is the axis whose branch is confirmed by run records (`compare.json`). The other fields are reflected in the profile, the prompt and tests, but no separate run record was kept for each axis.

## Control and trace

The two outbound actions (sending mail and confirming a calendar event) stop at the HumanInTheLoop approval gate. The approval request carries the recipients, subject, body and tool name as they are, and the approver answers approve or reject. No tool runs before approval; on rejection the agent reads the reason and produces an alternative output. Every run is stored in LangSmith run tree format.

**Approval gate (verified by run records)**

| Record | Request | Decision | Result |
|---|---|---|---|
| 03-act | Schedule change → `confirm_calendar` | approve | Calendar confirmed; change note and ICS created |
| 05-act | Reply on public licence → `send_email` | approve | Sent; one `outbox/*.eml` created |
| 06-rejected | Reply on data request → `send_email` | reject | Not executed. Approval request and follow-up created; outbox folder empty |

**Representative case — evt-1209-001 revised quote**: When the print vendor raised a quote from 890,000 KRW to 1,240,000 KRW, Archive Keeper read contract R-1001, budget R-1003 and rule R-1004, and `check_budget` calculated that it exceeds the 1,000,000 KRW approval limit by 240,000 KRW (a 39.3% increase). It wrote an approval request and a reply draft and did not send anything. Because the 110,000 KRW budget balance cannot cover the increase, that part stays as `[to confirm: budget line for reallocation]`.

**Trace of one case — evt-1209-006 (rejected approval)**

| Step | Content |
|---|---|
| Input | Hanbit City Archives requests training material (received 10:05, requested by 11 Dec) |
| Evidence read | R-1014 division of duties: approval line staff → manager → director; external mail goes after director approval |
| Tool calls (6) | `write_todos → read_event → get_record(R-1014) → save_artifact(reply draft) → save_artifact(approval request) → record_decision` |
| Approval result | reject — “External sending goes after director approval. First check whether the raw survey data contains personal information.” |
| Final action | Not sent. Approval request (`artifacts/결재요청_한빛시기록관_자료제공.md`), held draft and a de-identification follow-up |
| Verification | `outbox/` folder is empty — file evidence that nothing was sent |

**Record format**

- `trace.json`: per run `id`, `parent_id`, `run_type` (chain/llm/tool), `name`, `inputs`, `outputs`, `start_time`, `end_time`, `status`
- `marks`: input, approval_request, approval_decision, final — events during the run with timestamps
- `ledger.json`: thread state, content fingerprints, decisions, approvals and sending history — the basis for duplicate and materiality checks on the next event

## Run records and trust label

For the required minimum of five key run records, `records/` holds eight files (seven for the day and one for the profile comparison). Each file contains the input text, decision and evidence, a summary of tool calls, output content and the final message. The eight files under `records/` were produced in replay mode (`--mode replay`). Separately, the same seven events were run with a live model (`google_genai:gemini-3.1-pro-preview`, paid Tier 1, thinking_level=low) on 2026-12-20 and saved under `records_live/` (90 tool calls, 58 model calls, 0 errors; handled 1 · needs_confirmation 2 · hold 2 · silent 2).

### Live model run — 2026-12-20

The same seven events were run with `--mode live`. It uses the same `run_event` and the same `ledger.json` as the replay records; only the model is the real API.

- Model: `google_genai:gemini-3.1-pro-preview` (Gemini API paid Tier 1, thinking_level=low)
- Records: [records_live/](records_live) · figures: [build/facts_live.json](build/facts_live.json)
- Result: handled 1 · needs_confirmation 2 · hold 2 · silent 2 · 90 tool calls · 58 model calls · 0 errors
- Against `expected` in the replay records: 01, 02 and 07 match; on 03, 04, 05 and 06 the model stopped more conservatively at an approval request or hold.

| File | Case | Decision | Tool calls | Output |
|---|---|---|---:|---|
| `01-act.json` | Over-limit revised quote | handled | 12 | approval request, reply draft |
| `02-silent.json` | Same quote resent | silent | 2 | — |
| `03-act.json` | Meeting place and time change | handled | 9 | schedule change note, ICS |
| `04-act.json` | Four contest and training notices | handled | 13 | submission checklist |
| `05-act.json` | Request to use training material | handled | 8 | reply draft, sent copy (.eml) |
| `06-rejected.json` | External request for training material | rejected | 6 | approval request, held draft |
| `07-silent.json` | Monthly newsletter | silent | 2 | — |
| `b1-act.json` | Same quote, 3M KRW limit profile | handled | 7 | purchase order draft |

### Trust label (AI-TFL)

Like a nutrition label, each claim of this submission carries a grade. The label is computed from the repository by `tools/claims_measure.py` into `docs/claims.json`: overall grade **B** (lowest E), 6 claims and 3 unmeasured items.

| ID | Claim | Value | Grade | Evidence |
|---|---|---|---|---|
| C01 | 16 Deep Agents tools handle source lookup, calculation, outputs and records in one run | 16 | L2/code · **B** | [tools.py](../../src/archive_keeper/tools.py) |
| C02 | 7 events in one day are sorted by duplicate, materiality and eligibility rules (silence included) | 7 | L2/measured · **B** | [2026-12-09.jsonl](../../data/events/2026-12-09.jsonl) |
| C03 | Lookup and amount calculation grounded on 15 sample records | 15 | L2/measured · **B** | [data/records](../../data/records) |
| C04 | 14 regression tests passed, 0 failed (duplicates, materiality, approval, rejection included) | 14 | L2/measured · **B** | [test_policy.py](../../tests/test_policy.py) |
| C05 | External sending and calendar confirmation do not run before approval; rejection switches to an alternative output | — | L2/code · **C** | [agent.py](../../src/archive_keeper/agent.py) |
| C06 | Values that cannot be confirmed are never invented; they stay as `[to confirm: …]` | — | L1/ai · **E** | — |

**Unmeasured (no penalty)**

- Time saved on real institutional data (25–40 min → 30 s): estimate on synthetic data, not measured
- Integration success rate with real mail and calendar systems: sandbox adapter only, not integrated
- Judgement accuracy of free reasoning (`--mode live`): one 7-event live run on 2026-12-20 (Gemini 3.1 Pro) — a single sample, so we do not claim an accuracy figure

### Retracted and held items (3 reviewed: 2 corrected, 1 held, 0 withdrawn)

| Item | Before | Now | Reason | Checked |
|---|---|---|---|---|
| A follow-up on a handled thread was judged silent | resolved | corrected | Fixed: missing digest now counts as new. Issue #1, three tests added | 2026-12-09 |
| README said “11 passed” | document said 11 | corrected | Actual run is 14 passed; document now follows the run | 2026-12-15 |
| “25–40 min → 30 s” time saving | certain | held | Estimate on synthetic data; moved to unmeasured | 2026-12-15 |

Corrections made after outside feedback are recorded — see [issue #1](https://github.com/changgi/archive-keeper/issues/1) (Matt Abate, LangChain). Source: `docs/retracted.json`, `docs/retracted.md`.

## Reproduction and limits

The same results can be reproduced without any API key. In replay mode only the model responses follow the order in `scenarios/`; tool execution, calculation, the approval gate and output generation are performed by real code. What was not verified is listed under limits below.

```bash
git clone https://github.com/changgi/archive-keeper && cd archive-keeper
pip install -r requirements.txt
export PYTHONPATH=src
python -m archive_keeper.cli day --now 2026-12-09T12:00:00+09:00      # replay 7 events
python -m archive_keeper.cli compare --now 2026-12-09T12:00:00+09:00  # compare profiles
python -m pytest -q tests                                             # 14 passed
python submissions/langchain-personal-agent-2026/replay.py            # replay check (14 checks)

# live model and LangSmith tracing (needs a key)
cp .env.example .env    # enter ANTHROPIC_API_KEY etc.
python -m archive_keeper.cli day --mode live --model anthropic:claude-sonnet-4-5
```

### Repository layout

| Path | Content |
|---|---|
| `src/archive_keeper/agent.py` · `policy.py` | Deep Agents assembly, prompt, `interrupt_on` approval gate · fingerprints, duplicate and material change, limit/deadline/eligibility rules |
| `src/archive_keeper/tools.py` · `trace.py` | 16 tools (8/3/3/2) · callbacks to LangSmith run tree format |
| `data/profile.yaml` · `records/` (15) · `events` (7) | Single source of personalisation · sample records · one day of events |
| `outputs/day-2026-12-09/` | Outputs, 7 traces and results, ledger, outbox |
| `docs/claims.json` · `retracted.json` | Trust label · retracted and held items |
| `submissions/langchain-personal-agent-2026/` | Description, demo videos, run records, replay script |

### Known limits

| Limit | Detail |
|---|---|
| Synthetic data | All names, organisations and document numbers are fictional (Hanbit Archives); no real record is included |
| Sandbox adapters | Sending goes to `outbox/*.eml` and calendar confirmation to `artifacts/*.ics`. Real systems need adapter replacement, not included here |
| Replay decisions | Model response order follows `scenarios/`. Free reasoning is only in `--mode live` — 7 live records from 2026-12-20 are in `records_live/` |
| Attachments | PDF and HWP attachments are referenced by name only. Parsing a quote document is out of scope |
| Approval UI | The approver is set in the scenario file. A real app or messenger approval button is a next step |
| Local sLLM | An OpenAI-compatible local endpoint (`ARCHIVE_KEEPER_BASE_URL`) is coded and documented in `docs/OFFLINE_LOCAL_SLLM.md`, but was not executed |

### Next steps

1. Real integration: replace document management, mail and calendar adapters. The approval gate and ledger format stay.
2. Approval UI: approve, reject or edit-and-run on a mobile card.
3. Attachment parsing: extract amounts and items from quote PDFs and HWP files.

### What was not verified

- **Narration audio**: no person listened to the synthesised audio to check pronunciation or intonation. Video length (under 3 minutes), file size (under 2 MB), no silence longer than 1 second, and subtitles matching the narration sentences were checked with `ffprobe`, `silencedetect` and the build script.
- **Live model run**: the seven events were run once with a live model (`google_genai:gemini-3.1-pro-preview`) on 2026-12-20 (`records_live/`), but a single sample does not establish accuracy.
- **Institutional integration**: mail, calendar and document management were exercised only with sandbox adapters.
