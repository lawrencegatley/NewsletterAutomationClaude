"""
Sends the newsletter as an HTML email via Gmail API.
Infographic images are embedded inline (CID) so they render inside the email body.

Requires:
    - credentials.json (Google OAuth desktop app with Gmail API enabled)
    - GMAIL_RECIPIENT in .env (default recipient address)

Usage:
    python tools/send_gmail.py \
        --research .tmp/research_ai.json \
        --images .tmp/infographic_0.png .tmp/infographic_1.png \
        --to recipient@example.com

Auth flow:
    First run prints a URL — open it in your browser, approve access, paste the code back into the terminal.
    Token saved to token_gmail.json after that.
"""

import argparse
import base64
import io
import json
import os
import socket
import sys
from email.mime.image import MIMEImage
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

from dotenv import load_dotenv
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

load_dotenv()

SCOPES = ["https://www.googleapis.com/auth/gmail.send"]
TOKEN_PATH = "token_gmail.json"


def generate_logo_png(size: int = 220) -> bytes:
    """Render the Helia sun-over-panel mark as a transparent PNG."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.patches as mpatches

    fig, ax = plt.subplots(figsize=(size / 100, size / 100), dpi=100)
    fig.patch.set_alpha(0)
    ax.patch.set_alpha(0)
    ax.set_xlim(0, 200)
    ax.set_ylim(200, 0)   # match SVG top-down y axis
    ax.set_aspect("equal")
    ax.axis("off")

    cream, green = "#F4F1EA", "#2E8F6A"

    # Horizon
    ax.plot([20, 180], [130, 130], color=cream, linewidth=1.8, zorder=1)
    # Sun
    ax.add_patch(mpatches.Circle((100, 100), 34, color=green, zorder=3))
    # Rays
    for x1, y1, x2, y2 in [
        (100, 42, 100, 20), (100, 158, 100, 180),
        (42, 100, 20, 100), (158, 100, 180, 100),
        (58, 58, 42, 42),   (142, 58, 158, 42),
        (58, 142, 42, 158), (142, 142, 158, 158),
    ]:
        ax.plot([x1, x2], [y1, y2], color=cream, linewidth=2.2,
                solid_capstyle="round", zorder=4)
    # Panel grid
    ax.add_patch(mpatches.Rectangle(
        (40, 140), 120, 28, linewidth=1.4, edgecolor=cream, facecolor="none", alpha=0.75, zorder=2
    ))
    ax.plot([80, 80], [140, 168], color=cream, linewidth=1.4, alpha=0.75, zorder=2)
    ax.plot([120, 120], [140, 168], color=cream, linewidth=1.4, alpha=0.75, zorder=2)
    ax.plot([40, 160], [154, 154], color=cream, linewidth=1.4, alpha=0.75, zorder=2)

    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", pad_inches=0.08, transparent=True)
    plt.close(fig)
    buf.seek(0)
    return buf.read()


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("localhost", 0))
        return s.getsockname()[1]


def get_credentials():
    creds = None
    if Path(TOKEN_PATH).exists():
        creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not Path("credentials.json").exists():
                print("ERROR: credentials.json not found.", file=sys.stderr)
                sys.exit(1)
            port = _free_port()
            flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
            print("\n" + "=" * 60, flush=True)
            print("GOOGLE AUTHORIZATION REQUIRED", flush=True)
            print("Copy the URL below and open it in your browser.", flush=True)
            print("=" * 60 + "\n", flush=True)
            creds = flow.run_local_server(port=port, open_browser=False)
        Path(TOKEN_PATH).write_text(creds.to_json())
    return creds


def build_html(research: dict, image_cids: list[str]) -> str:
    topic = research["topic"]
    summary = research["summary"]
    sections = research.get("sections", [])
    cta = research.get("call_to_action", "")
    sources = research.get("sources", [])

    # Helia brand palette
    ABYSS  = "#0A1F2E"
    MARINE = "#1B5E8A"
    PHOTO  = "#2E8F6A"
    LEAF   = "#6FBE9A"
    PAPER  = "#F4F1EA"
    BONE   = "#ECE6D8"
    MIST   = "#D8E6EE"

    # Logo rendered as PNG and attached as CID — Gmail strips inline SVG
    logo_sm  = '<img src="cid:helia_logo" width="60" height="60" alt="Helia" style="display:block;">'
    logo_lg  = '<img src="cid:helia_logo" width="110" height="110" alt="Helia" style="display:block;margin:0 auto;">'
    logo_xs  = '<img src="cid:helia_logo" width="44" height="44" alt="Helia" style="display:block;margin:0 auto 12px;">'

    topic_display = topic.title()

    # Sections
    section_html = ""
    for i, section in enumerate(sections):
        cid = image_cids[i] if i < len(image_cids) else None

        key_points_html = ""
        for pt in section.get("key_points", []):
            key_points_html += (
                f'<tr>'
                f'<td style="padding:7px 10px 7px 0;vertical-align:top;width:18px;">'
                f'<span style="display:inline-block;width:7px;height:7px;border-radius:50%;'
                f'background:{PHOTO};margin-top:5px;"></span>'
                f'</td>'
                f'<td style="padding:7px 0;color:rgba(10,31,46,0.78);font-size:14px;line-height:1.6;">{pt}</td>'
                f'</tr>'
            )

        img_block = ""
        if cid:
            img_block = (
                f'<div style="text-align:center;margin:24px 0 8px;">'
                f'<img src="cid:{cid}" alt="{section["title"]}" '
                f'style="max-width:100%;border-radius:10px;">'
                f'</div>'
            )

        divider = (
            f'<div style="height:1px;background:{BONE};margin:0 0 36px;"></div>'
            if i > 0 else ""
        )

        section_html += (
            f'{divider}'
            f'<div style="margin-bottom:36px;">'
            f'<div style="font-family:\'Courier New\',monospace;font-size:10px;letter-spacing:0.14em;'
            f'text-transform:uppercase;color:{MARINE};margin-bottom:10px;">— Section {i+1:02d}</div>'
            f'<h2 style="font-family:Georgia,\'Times New Roman\',serif;font-weight:400;font-size:22px;'
            f'line-height:1.2;letter-spacing:-0.01em;color:{ABYSS};margin:0 0 14px;">{section["title"]}</h2>'
            f'<p style="color:rgba(10,31,46,0.75);font-size:15px;line-height:1.7;margin:0 0 18px;">{section["body"]}</p>'
            f'<table border="0" cellpadding="0" cellspacing="0" style="width:100%;">'
            f'{key_points_html}'
            f'</table>'
            f'{img_block}'
            f'</div>'
        )

    sources_html = ""
    if sources:
        source_items = "".join(f'<li style="margin-bottom:5px;">{s}</li>' for s in sources)
        sources_html = (
            f'<div style="margin:0 0 0;padding:20px 28px;background:{MIST};border-radius:0;">'
            f'<p style="font-family:\'Courier New\',monospace;font-size:10px;letter-spacing:0.12em;'
            f'text-transform:uppercase;color:{MARINE};margin:0 0 10px;">Sources</p>'
            f'<ul style="color:rgba(10,31,46,0.6);font-size:12px;margin:0;padding-left:16px;line-height:1.9;">'
            f'{source_items}'
            f'</ul>'
            f'</div>'
        )

    return f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{topic_display}</title>
</head>
<body style="margin:0;padding:0;background:{PAPER};font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Arial,sans-serif;">
<div style="max-width:660px;margin:0 auto;">

  <!-- ══ TOPBAR ══ -->
  <table width="100%" border="0" cellpadding="0" cellspacing="0"
         style="background:{ABYSS};padding:18px 32px;">
    <tr>
      <td style="vertical-align:middle;">
        <table border="0" cellpadding="0" cellspacing="0">
          <tr>
            <td style="vertical-align:middle;padding-right:14px;">{logo_sm}</td>
            <td style="vertical-align:middle;">
              <div style="font-family:Georgia,'Times New Roman',serif;font-size:30px;
                          color:{PAPER};letter-spacing:-0.01em;line-height:1;">helia</div>
              <div style="font-family:'Courier New',monospace;font-size:9px;letter-spacing:0.2em;
                          text-transform:uppercase;color:{LEAF};margin-top:3px;">Solar · est. 2024</div>
            </td>
          </tr>
        </table>
      </td>
      <td style="vertical-align:middle;text-align:right;">
        <span style="font-family:'Courier New',monospace;font-size:10px;letter-spacing:0.14em;
                     text-transform:uppercase;color:rgba(244,241,234,0.4);">Solar Newsletter</span>
      </td>
    </tr>
  </table>

  <!-- ══ HERO ══ -->
  <div style="background:{ABYSS};padding:52px 36px 60px;text-align:center;">
    <!-- Sun mark -->
    <div style="margin:0 auto 32px;text-align:center;">{logo_lg}</div>
    <div style="font-family:'Courier New',monospace;font-size:11px;letter-spacing:0.18em;
                text-transform:uppercase;color:{LEAF};margin-bottom:26px;">
      &#8212;&#8212; Solar Intelligence &#8212;&#8212;
    </div>
    <h1 style="font-family:Georgia,'Times New Roman',serif;font-weight:400;font-size:42px;
               line-height:1.1;letter-spacing:-0.025em;color:{PAPER};margin:0 0 22px;">
      {topic_display}
    </h1>
    <p style="color:rgba(244,241,234,0.7);font-size:16px;line-height:1.65;
              max-width:480px;margin:0 auto;">
      {summary}
    </p>
    <div style="margin-top:44px;padding-top:22px;border-top:1px solid rgba(244,241,234,0.1);">
      <span style="font-family:'Courier New',monospace;font-size:10px;letter-spacing:0.1em;
                   text-transform:uppercase;color:rgba(244,241,234,0.35);">
        Photovoltaic sector &nbsp;·&nbsp; {len(sections)} sections
      </span>
    </div>
  </div>

  <!-- ══ CONTENT ══ -->
  <div style="background:#ffffff;padding:40px 36px;">
    {section_html}
  </div>

  <!-- ══ CTA ══ -->
  <div style="background:{PHOTO};padding:36px;text-align:center;">
    <p style="color:#ffffff;font-size:16px;line-height:1.65;margin:0 0 22px;">{cta}</p>
    <div style="display:inline-block;border:1px solid rgba(255,255,255,0.4);
                border-radius:999px;padding:10px 26px;">
      <span style="font-family:'Courier New',monospace;font-size:11px;letter-spacing:0.14em;
                   text-transform:uppercase;color:#ffffff;">Learn more &#8594; helia.energy</span>
    </div>
  </div>

  {sources_html}

  <!-- ══ FOOTER ══ -->
  <div style="background:{ABYSS};padding:52px 36px 40px;text-align:center;">
    {logo_xs}
    <div style="font-family:Georgia,'Times New Roman',serif;font-size:22px;
                color:{PAPER};letter-spacing:-0.01em;margin-bottom:28px;">
      Power from <em style="font-style:italic;color:{LEAF};">here.</em>
    </div>
    <div style="height:1px;background:rgba(244,241,234,0.12);margin:0 auto 24px;max-width:200px;"></div>
    <p style="font-family:'Courier New',monospace;font-size:10px;letter-spacing:0.1em;
              text-transform:uppercase;color:rgba(244,241,234,0.35);margin:0;">
      Helia Newsletter System &nbsp;&#183;&nbsp; {topic_display}
    </p>
  </div>

</div>
</body>
</html>"""


def build_message(sender: str, to: str, subject: str, html: str, image_paths: list[str], image_cids: list[str]) -> dict:
    msg = MIMEMultipart("related")
    msg["From"] = sender
    msg["To"] = to
    msg["Subject"] = subject

    alternative = MIMEMultipart("alternative")
    alternative.attach(MIMEText(html, "html"))
    msg.attach(alternative)

    for img_path, cid in zip(image_paths, image_cids):
        if img_path and Path(img_path).exists():
            with open(img_path, "rb") as f:
                img = MIMEImage(f.read(), "png")
            img.add_header("Content-ID", f"<{cid}>")
            img.add_header("Content-Disposition", "inline", filename=Path(img_path).name)
            msg.attach(img)

    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    return {"raw": raw}


def send_newsletter(research: dict, image_paths: list[str], recipient: str):
    creds = get_credentials()
    service = build("gmail", "v1", credentials=creds)

    topic = research["topic"]
    subject = f"Newsletter: {topic}"

    # Save logo PNG and prepend to image lists so build_message attaches it
    logo_path = Path(".tmp/helia_logo.png")
    logo_path.write_bytes(generate_logo_png())

    all_paths = [str(logo_path)] + list(image_paths)
    all_cids  = ["helia_logo"] + [f"infographic_{i}" for i in range(len(image_paths))]
    infographic_cids = all_cids[1:]

    html = build_html(research, infographic_cids)
    message = build_message("me", recipient, subject, html, all_paths, all_cids)

    result = service.users().messages().send(userId="me", body=message).execute()
    print(f"Email sent to {recipient} (message ID: {result['id']})")
    return result["id"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--research", required=True, help="Path to research JSON")
    parser.add_argument("--images", nargs="*", default=[], help="Infographic PNG paths (in section order)")
    parser.add_argument("--to", default=os.getenv("GMAIL_RECIPIENT"), help="Recipient email address")
    args = parser.parse_args()

    if not args.to:
        print("ERROR: provide --to or set GMAIL_RECIPIENT in .env", file=sys.stderr)
        sys.exit(1)

    research = json.loads(Path(args.research).read_text())
    send_newsletter(research, args.images, args.to)


if __name__ == "__main__":
    main()
