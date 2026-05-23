# Newsletter Automation Workflow

## Objective
Given a topic, generate a complete newsletter with infographics and deliver it as a formatted HTML email via Gmail.

## Required Inputs
- **topic** — The subject of the newsletter (e.g. "AI in healthcare", "The future of remote work")
- **recipient** — Email address to send the newsletter to (or set `GMAIL_RECIPIENT` in `.env`)

## Required Setup (one-time)
1. Add `XAI_API_KEY` to `.env` — get it from console.x.ai
2. Add `GMAIL_RECIPIENT` to `.env` (default send-to address)
3. Place `credentials.json` in the project root — see **Google Cloud Setup** below
4. First run of `send_gmail.py` opens a browser for OAuth consent — token saved to `token_gmail.json` after that

## Tools
| Step | Tool | Input | Output |
|------|------|-------|--------|
| 1. Research | `tools/grok_research.py` | topic | `.tmp/research_{slug}.json` |
| 2. Infographics | `tools/generate_infographic.py` | research JSON + section index | `.tmp/infographic_{n}.png` |
| 3. Send | `tools/send_gmail.py` | research JSON + image paths + recipient | Email delivered |

## Execution Steps

### Step 1 — Research the topic
```bash
python tools/grok_research.py --topic "YOUR TOPIC HERE"
```
- Queries Grok-3 via xAI API
- Returns 3-4 sections, each with body copy, key points, and an infographic spec
- Output: `.tmp/research_{slug}.json`

**Check the output:** Read the JSON and verify the sections make sense. If a section's content is thin or the infographic data looks wrong, edit the JSON directly before proceeding — no need to re-run research.

### Step 2 — Generate infographics
Run once per section. Check the research JSON to see how many sections exist.

```bash
python tools/generate_infographic.py --research .tmp/research_{slug}.json --section 0 --output .tmp/infographic_0.png
python tools/generate_infographic.py --research .tmp/research_{slug}.json --section 1 --output .tmp/infographic_1.png
python tools/generate_infographic.py --research .tmp/research_{slug}.json --section 2 --output .tmp/infographic_2.png
# repeat for each section
```

**Check the output:** View the PNGs. If a chart looks wrong (bad scale, cluttered labels, wrong type for the data), edit the infographic spec in the research JSON and re-run that section only.

### Step 3 — Send the newsletter
```bash
python tools/send_gmail.py \
  --research .tmp/research_{slug}.json \
  --images .tmp/infographic_0.png .tmp/infographic_1.png .tmp/infographic_2.png \
  --to recipient@example.com
```
- Composes a styled HTML email with infographics embedded inline
- Sends via Gmail API from your authenticated Google account
- Prints the Gmail message ID on success

## Expected Output
An HTML email delivered to the recipient with:
- Dark-themed header with topic title and summary
- One section per research section: headline, body copy, bullet points, inline infographic
- Blue call-to-action footer
- Sources list at the bottom

---

## Google Cloud Setup (one-time)

You need a `credentials.json` file to allow the tool to send email via your Gmail account.

### Step 1 — Create a Google Cloud project
1. Go to [console.cloud.google.com](https://console.cloud.google.com)
2. Click the project dropdown (top left) → **New Project**
3. Name it `newsletter-automation` → **Create**

### Step 2 — Enable Gmail API
1. In your new project, go to **APIs & Services → Library**
2. Search for **Gmail API** → click it → **Enable**

### Step 3 — Configure OAuth consent screen
1. Go to **APIs & Services → OAuth consent screen**
2. Choose **External** → **Create**
3. Fill in:
   - App name: `Newsletter Automation`
   - User support email: your Gmail address
   - Developer contact: your Gmail address
4. Click **Save and Continue** through the remaining screens (no scopes needed here)
5. On the **Test users** screen, click **Add Users** → add your Gmail address → **Save**

### Step 4 — Create OAuth credentials
1. Go to **APIs & Services → Credentials**
2. Click **+ Create Credentials → OAuth client ID**
3. Application type: **Desktop app**
4. Name: `newsletter-automation-desktop`
5. Click **Create**
6. Click **Download JSON** on the confirmation dialog
7. Rename the downloaded file to `credentials.json`
8. Move it to the project root: `/home/lozz/PycharmProjects/AIClaudeCode/credentials.json`

### Step 5 — Authenticate
Run the send tool once — it will open a browser:
```bash
python tools/send_gmail.py --research .tmp/any_file.json --to youraddress@gmail.com
```
- Sign in with your Google account
- Click **Allow** on the permissions screen
- Token saved to `token_gmail.json` — future runs skip the browser step

---

## Edge Cases & Known Quirks

**Grok returns markdown fences around JSON**
The tool strips these automatically. If parsing still fails, check the raw response and manually clean the JSON in `.tmp/`.

**Images don't render in email client**
Some email clients (Outlook desktop) block CID-embedded images by default. The newsletter still reads correctly — images appear as blocked placeholders. Gmail, Apple Mail, and most mobile clients render them correctly.

**OAuth consent screen shows "unverified app" warning**
Expected for apps in testing mode. Click **Advanced → Go to Newsletter Automation (unsafe)** — safe to proceed since this is your own app accessing your own account.

**Token expires or revoked**
Delete `token_gmail.json` and re-run — the browser auth flow will repeat.

**Grok rate limits**
Grok-3 standard tier: check console.x.ai for current limits. This workflow makes 1 request — no issues expected.

## Self-Improvement Notes
_Document any new issues and fixes here as the workflow runs in production._
