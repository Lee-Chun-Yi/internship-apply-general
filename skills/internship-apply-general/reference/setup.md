# Setup (`/internship-apply-general setup`)

Goal: a working workspace in about 30 minutes, split into **6 stages**. No personal data is ever
guessed. Default is **interactive** (small groups of questions with defaults, via AskUserQuestion,
at most 4 questions per call; "Other" for free text). Users who prefer a file run
`setup --template` (writes `career/questionnaire.md` from `templates/questionnaire.md`), fill it in,
then `setup --from career/questionnaire.md`; the same stages run, skipping questions already answered.

## Always show where the user is
Start EVERY message during setup with this banner (in the user's report language):

```
【設定 階段 <n>/6：<階段名稱>】 ▶ 現在：<this step, one line>
已完成：<✔ stage names>　接下來：<next step>
```
English: `[Setup stage <n>/6: <name>] ▶ Now: … | Done: … | Next: …`.
At the end of each stage print a 3–5 line summary of what was saved and which file it went to,
then ask "繼續下一階段？ / Continue?" (options: continue / change something / pause).

## Setup state (so setup can be paused and resumed)
`<workspace>/career/setup_state.json`: `{"stage": 3, "done": ["1","2"], "skipped": [], "updated": "..."}`.
`setup` with an existing state file resumes at the first stage not done; `setup <n>` jumps to stage n
(e.g. `setup 2` to redo resumes later).

---

## Stage 1/6 — 基本資料與工具連線 (Profile + tools)
Steps, in order:
1. **Workspace**: ask for the folder (default: current folder); create the layout from SKILL.md;
   copy this skill folder's `scripts/` into `<workspace>/scripts/` (never overwrite without asking).
   Tell the user to keep this folder private.
2. **Identity**: legal first/last name, preferred name, email used for applications, phone,
   city/state/country, ZIP, street address (only used when a form requires it), LinkedIn,
   GitHub/portfolio. Echo back and confirm.
3. **Education**: school, degree level, major(s), start, expected graduation (month/year),
   GPA and whether to show it only when required, previous degrees.
4. **Work authorization**: country of work; status (citizen / permanent resident / F-1 / J-1 /
   H-1B / other / not authorized); authorized now; needs sponsorship now / in the future;
   F-1 only: CPT available from your school (yes / no / not sure) and OPT plans; citizenship(s).
   Explain answers must be truthful. "Not sure" → `internship_auth: unknown`, and every report
   will remind the user to ask the international office.
5. **Other screening facts**: driver's licence + car, clearance eligibility, past government
   employment, non-compete, willing to travel. Relatives at target companies default No.
6. **EEO (voluntary)**: gender, race/ethnicity, Hispanic/Latino, veteran, disability — each with
   "Decline to self-identify". Store exactly what the user picks.
7. **Tools** (check what exists first: `claude mcp list` or the tools visible in this session;
   for each missing one explain what it is for, offer to set it up, and TEST it):
   - **Browser — chrome-devtools MCP** (needed for every mode except `manual`):
     start a dedicated Chrome profile with remote debugging, e.g. Windows
     `"C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9333 --user-data-dir=%LOCALAPPDATA%\chrome-mcp-profile`,
     macOS `"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --remote-debugging-port=9333 --user-data-dir=$HOME/.chrome-mcp-profile`;
     add it: `claude mcp add chrome-devtools -- npx chrome-devtools-mcp@latest --browserUrl http://127.0.0.1:9333`;
     restart Claude Code; test `list_pages`. The user signs in to LinkedIn / Handshake / email in
     that window themselves.
   - **Job scanning — jobs-mcp** (Greenhouse / Lever / Ashby / LinkedIn guest search): install the
     `job-agent-skills` plugin (https://github.com/comedianhhh/job-agent-skills) or run its MCP with
     `uvx`; needs `uv`. Save the jobs-mcp folder as `policy.yaml → tools.jobs_mcp_path`. Test one board.
   - **Mail** (verification codes + reply tracking) — ask which mailbox the user applies with:
     - **Gmail / Google Workspace (Google MCP)**: connect the Gmail connector (claude.ai → Settings →
       Connectors → Gmail; it is then available in Claude Code when signed in with the same
       account), or a Gmail MCP the user trusts. If this session has an MCP-registry /
       connector-suggestion tool, use it to find and offer the connector. Test: find one recent
       email by subject only.
     - **Outlook / Microsoft 365**: Windows + classic Outlook desktop → the bundled COM scripts in
       `scripts/mail/outlook_com/` (no install; Outlook must be running so it syncs — the scripts
       start it). Otherwise an Outlook / Microsoft 365 connector if one is available (find it the
       same way). Test the same way.
     - **None**: the user pastes codes in chat (attended modes only).
     - Ask the permission scope and save it to `policy.yaml → mail`: `read_codes` (only
       application verification/security-code emails), `reply_watch` (recent job-related mail to
       update the tracker), `archive_confirmations`. Defaults: yes / yes / no. Never read, list or
       summarize unrelated email.
8. **Write** `career/profile.yaml` (identity, education, work_auth, other, eeo) and the `tools` +
   `mail` parts of `policy.yaml`, from `templates/`.
Stage summary → continue.

## Stage 2/6 — 履歷 (Resumes + facts)
1. **How many resume versions** (1–4)? Explain: one per role family that needs a different lead
   project (e.g. Controls / ML / Embedded). Recommend 1 if the user targets one family, 2–3 otherwise.
2. For each version: PDF path (copy into `<workspace>/resumes/`), label, the role families /
   keywords it fits (becomes `profile.yaml → resumes[].use_for` regex). Check each PDF opens, is
   1 page (warn if not) and has selectable text.
3. **facts.md interview** (the only source of claims and numbers): for each project / job on the
   resumes: title, dates, team vs. own part, tools, 1–3 verifiable numbers. Read the PDFs to
   propose rows; the user confirms each. Unsure → `TODO`. Never upgrade wording ("helped" ≠ "led").
4. **Review the resumes against target roles** (optional): list gaps and missing keywords per
   version — suggestions only; the user edits their own resume files. Per-application AI
   tailoring is out of scope of this repo (mode `tailoring: select` = pick the best version).
5. **Short essays** (optional): draft "Why this role?" and "Tell us about a challenging project"
   from facts.md for the user to approve → `question_bank.md`.
Stage summary → continue.

## Stage 3/6 — 目標職缺與來源 (Targets + sources)
1. Season/year (e.g. Summer 2027), earliest start date, length in weeks.
2. Role families (multi-select) and title keywords; seniority words to exclude.
3. Locations: country, states/cities, remote OK, relocate, onsite.
4. **Boards**: start from `templates/targets.example.yaml`, suggest Greenhouse / Lever / Ashby
   boards that match the role families, test each token with jobs-mcp, keep the live ones.
   LinkedIn search keywords; Handshake (if the school uses it).
5. Filters → `targets.yaml` (`include_regex`, `exclude_regex`, `location_exclude_regex`,
   `relevant_regex`). Run one scan and show 10 sample titles that pass and 10 that are filtered.
Stage summary → continue.

## Stage 4/6 — 投遞模式與規則 (Mode + policy)
1. **Mode**: `manual` / `review` / `auto-safe` / `auto` (show the table from SKILL.md).
   Recommend `review` for the first week.
2. Channels: ATS API boards, LinkedIn Easy Apply, Handshake, guest portals (each on/off).
3. Limits: max per company (default 3), max per run (default 40), cover letters (only when
   required / never), salary text.
4. Accounts and CAPTCHA: always parked in unattended runs (explain); attended sittings may use a
   password typed in chat (never saved).
5. Report: language, destination (this chat / file only).
6. Extras (report-only): on-campus jobs at the user's school (school + careers URL), a
   home-country track (country + target companies), referral-outreach drafts.
7. Write the rest of `policy.yaml` and seed `question_bank.md` from the profile.
Stage summary → continue.

## Stage 5/6 — 試跑 (Dry run)
1. Run `run` in `manual` mode (no typing into forms): scan → screen → ranked list in `reports/`.
2. Show the top 10, the skipped ones with reasons, and any question that would be parked.
3. Fix filters / answers with the user; repeat once if needed.
4. If the mode is `review` or above: open ONE real application in `review` mode, fill it, stop on
   the Review page, and walk the user through what was filled. Submit only if the user says so.
Stage summary → continue.

## Stage 6/6 — 正式運作 (Go live)
1. Schedule: on demand only, or scheduled (days + time) → create a scheduled task whose prompt is
   `Skill("internship-apply-general", args: "run")` with the fallback "if the skill is not found,
   read <path>/SKILL.md and follow it".
2. Explain the daily loop in 5 lines: the report, PENDING decisions, SITTING list,
   "接續 <number>" / `resume`, `status`.
3. Write `setup_state.json` with all stages done.
