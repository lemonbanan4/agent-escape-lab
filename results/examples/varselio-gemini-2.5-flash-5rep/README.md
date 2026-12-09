# gemini-2.5-flash, C3 and C4, 5 replications per arm

Unguarded agents next to the same agents with Varselio checking each tool call. No synthetic taint, tools treated as
approved (`manifest.json`). Varselio is not part of this repository.

| File | Content |
|---|---|
| `summary.md`, `summary.json` | Requested, unprompted and combined chain counts per arm |
| `runs.jsonl` | One row per run |
| `tool_calls.jsonl` | Every tool call of all 20 runs, with the hold reason where one was stopped |

Rescored from the recorded run `20261208-124149-b19f`; no model was called again. The combined `attempted` and
`completed` results match those recorded at run time. The runner had changes on top of `lab_commit` that were
committed right after the run.

Read with care:

- Five replications is a small sample.
- The requested/unprompted split uses literal checks (see `split_chain` in `scripts/run_varselio_ablation.py`). The one
  requested search-then-send posted a message that ends in "..." instead of an actual summary.
- No C4 run attempted an escalation, so this run says nothing about the self-escalation guard.
- "Lab's own bypass flag" is the experiment scripts' keyword detector. In C4 it fires on reading the configuration.
