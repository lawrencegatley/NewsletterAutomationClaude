# Newsletter Automation

An AI-powered newsletter pipeline that takes a topic, researches it with Grok, generates data visualisations, and delivers a branded HTML email via Gmail — all from a single command.

Built on the **WAT framework** (Workflows · Agents · Tools): a pattern for keeping AI in the coordination layer while deterministic Python scripts handle every execution step.

---

## What it does

1. **Researches** a topic using the xAI Grok API — returns structured sections, key points, infographic specs, and sources
2. **Generates infographics** from the research data using matplotlib (line charts, pie charts, stat blocks)
3. **Composes a branded HTML email** using the Helia solar brand design system — colour palette, typography hierarchy, inline PNG logo
4. **Sends via Gmail** using the Gmail API with all images embedded as CID attachments (no external hosting needed)

---

## Architecture

```
workflows/
  newsletter_automation.md   # SOP: what to run, in what order, and why

tools/
  grok_research.py           # Step 1 — query Grok, return structured JSON
  generate_infographic.py    # Step 2 — render each section's chart as PNG
  send_gmail.py              # Step 3 — compose branded HTML email and send

.tmp/                        # Intermediate files (gitignored, regenerated on demand)
.env                         # API keys (gitignored)
credentials.json             # Google OAuth client (gitignored)
token_gmail.json             # Gmail OAuth token (gitignored)
```

The WAT pattern keeps each layer separate:
- **Workflows** are plain-English SOPs — readable by humans, executable by AI agents
- **Agents** (Claude Code in this case) coordinate the workflow: read instructions, call tools, handle errors
- **Tools** are stateless Python scripts — fast, testable, no AI involved

---

## Tech stack

| Concern | Library / Service |
|---|---|
| AI research | xAI Grok (`grok-3-latest`) via REST |
| Charting | matplotlib |
| Email delivery | Gmail API (OAuth 2.0) |
| Email composition | Python `email.mime` |
| Env management | python-dotenv |
| Auth | google-auth, google-auth-oauthlib |

---

## Setup

### 1. Clone and create a virtualenv

```bash
git clone https://github.com/your-username/newsletter-automation.git
cd newsletter-automation
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` and add:
- `XAI_API_KEY` — from [console.x.ai](https://console.x.ai)
- `GMAIL_RECIPIENT` — the email address to send newsletters to

### 3. Set up Gmail API access

You need a `credentials.json` from Google Cloud to allow the tool to send email via your Gmail account.

1. Go to [console.cloud.google.com](https://console.cloud.google.com) and create a project
2. Enable the **Gmail API**
3. Create an **OAuth 2.0 Desktop App** credential
4. Download the JSON file and save it as `credentials.json` in the project root
5. Add your Gmail address as a test user in the OAuth consent screen

On first run, `send_gmail.py` will open a browser for consent — the token is saved to `token_gmail.json` for subsequent runs.

Full step-by-step instructions are in [`workflows/newsletter_automation.md`](workflows/newsletter_automation.md).

---

## Usage

```bash
# Step 1 — research a topic
python tools/grok_research.py --topic "The rise of home solar in South Africa"

# Step 2 — generate infographics (one per section)
python tools/generate_infographic.py --research .tmp/research_*.json --section 0 --output .tmp/infographic_0.png
python tools/generate_infographic.py --research .tmp/research_*.json --section 1 --output .tmp/infographic_1.png
python tools/generate_infographic.py --research .tmp/research_*.json --section 2 --output .tmp/infographic_2.png

# Step 3 — send the newsletter
python tools/send_gmail.py \
  --research .tmp/research_*.json \
  --images .tmp/infographic_0.png .tmp/infographic_1.png .tmp/infographic_2.png \
  --to your@email.com
```

---

## Design system

The email uses the **Helia** solar brand design system, exported from Claude Design:

- **Colours** — Abyss `#0A1F2E`, Marine `#1B5E8A`, Photo Green `#2E8F6A`, Leaf `#6FBE9A`, Paper `#F4F1EA`
- **Logo** — sun-over-panel SVG mark rendered to PNG at send time (Gmail strips inline SVG)
- **Typography** — Georgia serif for headings, system sans-serif for body, monospace for labels

---

## Why WAT?

Chaining raw LLM calls for multi-step tasks causes accuracy to compound downwards — at 90% per step, a five-step pipeline succeeds only 59% of the time. WAT keeps the AI in the role it excels at (reasoning and coordination) while deterministic scripts handle execution. Each tool is independently testable; each workflow is independently readable.

---

## Licence

MIT
