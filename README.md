# internship-apply-general

A Claude Code skill that runs an internship or job application pipeline for you, from a guided setup
to scheduled rounds. Each round discovers postings, screens them against your hard constraints, fills
forms **truthfully** from your own facts, archives every submission, and **parks** anything blocked so
you can resume it later from the exact step.

[繁體中文說明在下方](#繁體中文)

> ⚠ You are responsible for every application sent in your name. Start in `review` mode, read what it
> fills, and only move to an `auto` mode once you trust it. Some sites' terms forbid automated use;
> LinkedIn in particular may restrict accounts. The skill never solves CAPTCHAs, never creates accounts
> or signs in during unattended runs, and never invents answers.

## What it does
- **Staged setup** (6 stages; every message shows which stage you are in and what comes next):
  1. Profile and tools: identity, education, work authorization, EEO, chrome-devtools MCP, jobs-mcp,
     and mail (Gmail connector / Outlook desktop / Outlook connector / none).
  2. Resumes: 1–4 versions, which roles each one fits, and a `facts.md` interview.
  3. Targets: season, roles, locations, job boards (each token is tested).
  4. Mode and policy.
  5. Dry run.
  6. Go live: on demand or scheduled.

  Answer interactively, or run `setup --template`, fill in `career/questionnaire.md`, then run
  `setup --from career/questionnaire.md`.
- **Submission modes**: `manual` (it finds postings and prepares answers; you apply), `review` (it fills
  forms and stops at Submit), `auto-safe` (it auto-submits guest Greenhouse, Lever and Ashby forms only),
  `auto` (it also does LinkedIn Easy Apply, Handshake and guest portals).
- **Rounds** (`run`): reply watch → scan and triage → evaluate → submit per mode → reconcile → report.
  Subagents run in parallel, and a checkpoint is saved after each phase.
- **Park and resume**: a blocked form (unknown question, login, CAPTCHA, email code) is filled as far as
  possible and left open. You answer in chat, then say `resume <n>` or `resume all`.
- **Reports**: a PENDING decision sheet, and a SITTING list grouped by what you have to do (press
  Submit, solve a CAPTCHA, sign in, create an account, …).

## Requirements
- [Claude Code](https://claude.com/claude-code) (CLI or desktop app).
- Google Chrome with the **chrome-devtools MCP**:
  `claude mcp add chrome-devtools -- npx chrome-devtools-mcp@latest --browserUrl http://127.0.0.1:9333`.
  Start Chrome with `--remote-debugging-port=9333 --user-data-dir=<a separate profile folder>`.
- Python 3.10+, [uv](https://docs.astral.sh/uv/), and `pyyaml`.
- **jobs-mcp** from [job-agent-skills](https://github.com/comedianhhh/job-agent-skills) (MIT), used for
  scanning Greenhouse, Lever, Ashby and LinkedIn guest search.
- Optional mail access, used only for verification codes, reply tracking and archiving confirmations.
  Each of these is a separate permission you grant in setup:
  - Gmail: the Gmail connector (claude.ai → Settings → Connectors).
  - Outlook on Windows: classic Outlook desktop, through the bundled COM scripts.
  - Microsoft 365: a connector.

## Install
Option A, as a plugin:
```
/plugin marketplace add Lee-Chun-Yi/internship-apply-general
/plugin install internship-apply-general@internship-apply-general
```
Option B, by copying the skill folder:
```bash
git clone https://github.com/Lee-Chun-Yi/internship-apply-general
```
Then copy `skills/internship-apply-general` into `~/.claude/skills/` (personal) or into
`<project>/.claude/skills/` (one project).

Then, in an empty private folder:
```
/internship-apply-general setup
```

## Usage
| Command | What it does |
|---|---|
| `setup` / `setup --template` / `setup --from <file>` / `setup <n>` | Guided setup, the questionnaire file, or redo stage n |
| `run` | One round (unattended-safe) |
| `resume [<number>\|<company>\|all]` | Continue parked applications |
| `resume-run [<date>]` | Continue a round that was cut off |
| `sitting` | Work through the SITTING list together |
| `status` | Read-only summary |

## Your data stays local
Everything personal lives in **your workspace folder**: profile, facts, resumes, tracker and the archive.
Nothing personal goes into this repo. Keep the workspace private: do not commit it to a public repository.
Passwords you type in chat are used for that one action only, and are never written to files or passed
to subagents.

## Layout
```
skills/internship-apply-general/
  SKILL.md                 modes, non-negotiables
  reference/               setup stages, orchestration, steps, portal tips, rules, checkpoint/resume, report
  templates/               example profile/policy/targets/facts/tracker + bilingual questionnaire
  scripts/                 scan, triage, prescreen (with --self-test), carryover, save_applied, lint_answers
  scripts/mail/outlook_com Outlook desktop helpers (read code / recent mail read-only / archive confirmations)
```

## Credits and license
- Job-board scanning: **jobs-mcp** from [job-agent-skills](https://github.com/comedianhhh/job-agent-skills)
  by Nianzhi Li (MIT). It is a dependency; it is not copied here.
- This project is under the [MIT License](LICENSE). Use, modify and share it freely.

---

## 繁體中文

這是一個 Claude Code skill，幫你跑實習或工作的投遞流程，從引導式設定一路到排程自動執行。每一輪會找職缺、依你的硬性條件篩選、依你自己的資料**誠實**填表、每一筆送出都存檔。卡住的申請會**暫停保留**，之後可以從原本的步驟接續。

> ⚠ 用你名義送出的每一份申請都由你負責。建議先用 `review` 模式，確認它填的內容，信任之後再換成自動模式。部分網站的使用條款禁止自動化操作（尤其是 LinkedIn，可能限制帳號）。本工具不會解 CAPTCHA；無人值守時不會登入或建帳號；也不會自己編造答案。

**設定分 6 個階段**，每則訊息都會顯示「現在在第幾階段、要做什麼、下一步是什麼」：

1. 基本資料與工具：個人資料、學歷、工作身分、EEO，以及 chrome-devtools MCP、jobs-mcp、信箱（Gmail 連接器／Outlook 桌面版／Outlook 連接器／不用）。
2. 履歷：要幾個版本、每份適合哪些職位，並訪談建立 `facts.md`。
3. 目標：季節、職位類型、地點、職缺看板（會逐一測試）。
4. 投遞模式與規則。
5. 試跑。
6. 正式運作：手動執行或排程。

可以用互動方式回答；也可以先執行 `setup --template`，填好 `career/questionnaire.md`，再執行 `setup --from career/questionnaire.md`。

**投遞模式**：

| 模式 | 說明 |
|---|---|
| `manual` | 只找職缺、準備答案，由你自己投 |
| `review` | 幫你填好表，停在 Submit 前等你確認 |
| `auto-safe` | 只自動送出不需登入的 Greenhouse／Lever／Ashby 表單 |
| `auto` | 再加上 LinkedIn Easy Apply、Handshake 和不需登入的其他網站 |

**接續**：卡住的申請（不知道答案、要登入、CAPTCHA、驗證碼）會填到能填的地方，並保留分頁。你在對話中回答後，說「`resume <編號>`」或「`resume all`」就會從斷點接續。

**資料只放在你自己的資料夾**：個人資料、履歷、追蹤表和存檔都只放在你的 workspace，不會進這個 repo。請不要把 workspace 推到公開 repo。你在對話中提供的密碼只用於當下那個動作，不會寫進檔案，也不會交給子代理。

**授權**：MIT，可自由使用、修改、散布。職缺掃描使用 [job-agent-skills](https://github.com/comedianhhh/job-agent-skills) 的 jobs-mcp（MIT，Nianzhi Li）。
