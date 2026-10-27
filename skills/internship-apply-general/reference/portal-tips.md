# Portal tips (learned the hard way)

## Greenhouse
- Company-wrapped boards: `https://job-boards.greenhouse.io/embed/job_app?for=<board>&token=<id>`.
- Fill text/essays by click + type_text, essays first; upload the resume LAST; comboboxes: click,
  type the option, Enter (ignore phone-country options inside `.iti`); single-line inputs cap at 255 chars.
- After Submit an 8-character security code is emailed. With Outlook desktop:
  `scripts/mail/outlook_com/get_gh_code.ps1 -Exclude "<codes used this run>"` (poll ~10 s, up to
  90 s). With a mail connector: search only subject "Security code for your application". Never
  read other mail.

## Lever / Ashby / SmartRecruiters
- Lever with hCaptcha often rejects automated browsers → park as `captcha`.
- Ashby: radios/checkboxes via label clicks; Yes/No are buttons; reCAPTCHA after Submit → park.
- SmartRecruiters: dropdown items live in shadow roots (walk `shadowRoot`); a bot check before the
  form → park. City is a typeahead: type, wait, ArrowDown, Enter.

## Workday (attended modes; unattended runs park at the sign-in screen)
- "How did you hear about us" is a multiselect prompt: use real clicks (snapshot uid → click) on a
  freshly loaded, signed-in page; JS clicks can break the sources API for the session (reload + sign in).
- Checkbox grids and questionnaire textareas: JS setters can look fine yet the server rejects them
  ("Answer all required questions") → use real clicks and real typing (focus + type_text).
- File uploads and some date inputs work only with the tab in front (`select_page bringToFront`).
- Never click Back on the Self-Identify (CC-305) page — it opens "Discard application?"; click Continue.
- Saved steps persist after a reload; Self-Identify must be refilled.
- Anchor option regexes (`^I am not a veteran$`), or a longer option that contains the text matches first.
- Some city fields reject periods ("St. Paul") → spell it out ("Saint Paul").

## SuccessFactors / Taleo / Avature / Cornerstone / amazon.jobs
- SuccessFactors: "Apply now" dropdown → manual option; a privacy dialog Accept needs a real click;
  combobox inputs have ids like `NNN:_input` with `aria-owns` → their listbox; a date may need DD/MM/YYYY.
- Resume parsers (Avature, Cornerstone, SuccessFactors) often invent "skills" or turn projects
  into employment rows: review and delete anything not in facts.md before submitting.
- amazon.jobs: email code at sign-in (expires in ~3 minutes — ask the user for it right after
  triggering it); text answers often cap at 200 characters; an "AI preference" modal may block
  Submit (voluntary; does not affect evaluation).

## Eightfold / Phenom / Oracle
- Eightfold: an AI-notice / privacy modal can block the resume upload until accepted; a second
  application may pre-attach the old resume — delete it and confirm the filename on Review.
- Free-text city/street fields may ignore setter values → type them.

## iCIMS
- hCaptcha at login → always the user's (SITTING ②).

## General
- After a reload many portals sign you out; in attended modes ask for the password again (never store it).
- If a field is invalid but looks filled, the framework did not see the change: retype it for real.
