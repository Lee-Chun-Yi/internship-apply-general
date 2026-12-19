# Bot checks: avoid them, detect them, fall back

Tested 2026-12-18 on the shared Chrome (port 9333): bot.sannysoft.com passes every check
(`navigator.webdriver` missing, no Selenium/Phantom/headless traces). Most blocks come from
behaviour or the profile's cookie reputation. Some sites detect the automation connection itself:
an A/B test the same day (same PC, IP and URL) showed a fresh Chrome without
`--remote-debugging-port` loading Target search normally, while the shared Chrome got
"Press & hold" even in an `isolatedContext`. The debugging connection is also why the user is
sometimes blocked when they browse in this profile by hand.

## 1. Habits that keep us under the radar (always)
- **No page scripts on bot-protected sites.** Don't call `evaluate_script` on retail / careers sites
  behind PerimeterX/HUMAN, Akamai, Cloudflare, DataDome (Walmart, Target, Workday tenants, etc.).
  Injected scripts leave a traceable source in error stacks. Read pages with `take_snapshot`. To
  confirm which tab you're on, use the URL `list_pages` prints for your pageId; don't use
  `location.href`.
- **Real input.** `click` on a snapshot uid, then `type_text`. Use `fill` only on plain ATS forms
  (Greenhouse/Lever/Ashby) where it's known to work.
- **Human pace.** Wait 2–6 s (random) between page loads and 0.5–2 s between form actions. Don't load
  more than about 15 pages per site per 10 minutes.
- **One session per site at a time.** Several agents hitting the same site in parallel look like a
  bot farm. Run a site's items one after another; parallelise across different sites.
- **Don't hammer after a block.** Never reload a blocked page more than once.

## 2. Detecting a block (after every navigation)
Treat the page as BLOCKED if the snapshot or title shows any of:
- "Robot or human?", "Press & Hold" / "press and hold", `px-captcha` (PerimeterX/HUMAN — Walmart)
- "Access Denied" with a "Reference #" (Akamai)
- "Just a moment…", "Verify you are human", "Checking your browser" (Cloudflare)
- "unusual traffic", "are you a robot", "blocked", HTTP 403/429 error pages
- an hCaptcha / reCAPTCHA / Turnstile iframe that appears before the form, not after Submit

A CAPTCHA that appears **after Submit** is not a block: park it as `captcha` (see rules.md).

## 3. Fallback ladder (automatic; stop at the first step that works)
1. **Wait and retry once.** Wait 30–60 s (random), then `navigate_page` the same pageId to the
   same URL once.
2. **Clean context.** Open the URL with `new_page` and `isolatedContext: "fallback-<site>"`. It's
   the same Chrome with empty cookies and storage, so the flagged cookies are gone (tested on
   walmart.com 2026-12-18). Limits: you're signed out there, so use it only for pages that need
   no login (job search, posting pages, guest applications). Keep using that same context name for
   the rest of that site in this run.
3. **Cool down the site.** Still blocked: stop that site for this run (at least 30 min). Park every
   remaining item from it as `bot_block` with the URL and which step failed, and move on to other
   sites.
4. **Hand to the user.** A `bot_block` item goes on the SITTING list. The user opens it by hand
   (passing any "press & hold" or CAPTCHA themselves, never the agent), then says `resume <n>`.

**Connection-level blocks: skip steps 1–2.** If the very first load of a site shows a challenge
(Target: "Human verification" / "Press & hold", HTTP 435), or the site is listed below, retrying
and `isolatedContext` won't help, since the shared Chrome itself is what's detected. Go straight
to step 3: park its items as `bot_block` with a note `connection-level`, so the user knows to
open them in their normal Chrome, not the Chrome MCP window. An unattended run never launches a
second Chrome or drives the screen with agent-desktop to get around this. Known connection-level
sites: Target (2026-12-18). Add others here when found.

Never do any of these: solve or click through a CAPTCHA / "press & hold" challenge, change the user
agent or other fingerprints to dodge a check, rotate IPs/VPNs, or create a new account to get past
a block.

## 4. Background-tab limits (seen on Walmart 2026-12-18)
In a `background: true` tab, `take_screenshot` times out (`Page.captureScreenshot timed out`), and
some controls never become clickable ("did not become interactive"), e.g. fulfillment radios and
spec panels such as "More details". Read the facts from the snapshot first. If you still need the
control, `select_page` with `bringToFront: true` on your pageId, take a fresh snapshot and retry
once. Don't retry the click in the background. Some controls stay unclickable even in front
(e.g. Walmart's "Pickup · Get it nearby" radio when the selected store has no stock): treat them as
inert and find another route to the same information.

## 5. If the main profile keeps getting blocked by hand too
For a connection-level site (section 3), the user should use their normal Chrome for it instead.
Otherwise the profile's cookies for that site are flagged. Ask the user to clear that one site's data in the
Chrome MCP window (padlock icon → Site settings → Delete data), not the whole profile, since
LinkedIn/Handshake logins live there. Then load the site once by hand before letting the agent
back on it.
