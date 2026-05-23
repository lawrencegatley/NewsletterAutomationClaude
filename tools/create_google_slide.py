"""
Assembles a newsletter into a Google Slides presentation.
Creates one slide per section: title + body + infographic image.

Requires:
    - credentials.json (Google OAuth desktop app credentials)
    - GOOGLE_SLIDES_FOLDER_ID in .env (optional, defaults to My Drive root)

Usage:
    python tools/create_google_slide.py \
        --research .tmp/research_ai.json \
        --images .tmp/infographic_0.png .tmp/infographic_1.png \
        --output-url

Auth flow:
    First run opens a browser for OAuth consent. Token saved to token.json.
"""

import argparse
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

load_dotenv()

SCOPES = [
    "https://www.googleapis.com/auth/presentations",
    "https://www.googleapis.com/auth/drive.file",
]

SLIDE_WIDTH = 9144000   # EMU (English Metric Units) — 10 inches
SLIDE_HEIGHT = 5143500  # EMU — 7.5 inches

BRAND_COLOR = {"red": 0.176, "green": 0.420, "blue": 0.894}  # #2D6BE4
DARK_COLOR = {"red": 0.118, "green": 0.161, "blue": 0.231}   # #1E293B
LIGHT_BG = {"red": 0.973, "green": 0.980, "blue": 0.988}     # #F8FAFC


def get_credentials():
    creds = None
    if Path("token.json").exists():
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not Path("credentials.json").exists():
                print("ERROR: credentials.json not found. Download it from Google Cloud Console.", file=sys.stderr)
                sys.exit(1)
            flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
            creds = flow.run_local_server(port=0)
        Path("token.json").write_text(creds.to_json())
    return creds


def upload_image(drive_service, image_path: str) -> str:
    media = MediaFileUpload(image_path, mimetype="image/png")
    file = drive_service.files().create(
        body={"name": Path(image_path).name},
        media_body=media,
        fields="id",
    ).execute()
    file_id = file["id"]
    drive_service.permissions().create(
        fileId=file_id,
        body={"type": "anyone", "role": "reader"},
    ).execute()
    return f"https://drive.google.com/uc?id={file_id}"


def pt(inches: float) -> int:
    return int(inches * 914400)


def build_title_slide(presentation_id: str, topic: str, summary: str) -> list:
    slide_id = "title_slide"
    title_id = "title_text"
    sub_id = "subtitle_text"

    return [
        {
            "createSlide": {
                "objectId": slide_id,
                "insertionIndex": 0,
                "slideLayoutReference": {"predefinedLayout": "BLANK"},
            }
        },
        {
            "updatePageProperties": {
                "objectId": slide_id,
                "pageProperties": {
                    "pageBackgroundFill": {
                        "solidFill": {"color": {"rgbColor": DARK_COLOR}}
                    }
                },
                "fields": "pageBackgroundFill",
            }
        },
        {
            "createShape": {
                "objectId": title_id,
                "shapeType": "TEXT_BOX",
                "elementProperties": {
                    "pageObjectId": slide_id,
                    "size": {"width": {"magnitude": pt(8.5), "unit": "EMU"},
                             "height": {"magnitude": pt(1.5), "unit": "EMU"}},
                    "transform": {"scaleX": 1, "scaleY": 1,
                                  "translateX": pt(0.25), "translateY": pt(2.2),
                                  "unit": "EMU"},
                },
            }
        },
        {
            "insertText": {"objectId": title_id, "text": topic}
        },
        {
            "updateTextStyle": {
                "objectId": title_id,
                "style": {
                    "fontSize": {"magnitude": 40, "unit": "PT"},
                    "foregroundColor": {"opaqueColor": {"rgbColor": {"red": 1, "green": 1, "blue": 1}}},
                    "bold": True,
                },
                "fields": "fontSize,foregroundColor,bold",
            }
        },
        {
            "createShape": {
                "objectId": sub_id,
                "shapeType": "TEXT_BOX",
                "elementProperties": {
                    "pageObjectId": slide_id,
                    "size": {"width": {"magnitude": pt(8.5), "unit": "EMU"},
                             "height": {"magnitude": pt(1.2), "unit": "EMU"}},
                    "transform": {"scaleX": 1, "scaleY": 1,
                                  "translateX": pt(0.25), "translateY": pt(3.9),
                                  "unit": "EMU"},
                },
            }
        },
        {
            "insertText": {"objectId": sub_id, "text": summary}
        },
        {
            "updateTextStyle": {
                "objectId": sub_id,
                "style": {
                    "fontSize": {"magnitude": 16, "unit": "PT"},
                    "foregroundColor": {"opaqueColor": {"rgbColor": {"red": 0.8, "green": 0.85, "blue": 0.9}}},
                },
                "fields": "fontSize,foregroundColor",
            }
        },
    ]


def build_section_slide(slide_index: int, section: dict, image_url: str | None) -> list:
    slide_id = f"section_{slide_index}"
    title_id = f"sec_title_{slide_index}"
    body_id = f"sec_body_{slide_index}"
    img_id = f"sec_img_{slide_index}"

    requests = [
        {
            "createSlide": {
                "objectId": slide_id,
                "insertionIndex": slide_index + 1,
                "slideLayoutReference": {"predefinedLayout": "BLANK"},
            }
        },
        {
            "updatePageProperties": {
                "objectId": slide_id,
                "pageProperties": {
                    "pageBackgroundFill": {
                        "solidFill": {"color": {"rgbColor": LIGHT_BG}}
                    }
                },
                "fields": "pageBackgroundFill",
            }
        },
        {
            "createShape": {
                "objectId": title_id,
                "shapeType": "TEXT_BOX",
                "elementProperties": {
                    "pageObjectId": slide_id,
                    "size": {"width": {"magnitude": pt(8.5), "unit": "EMU"},
                             "height": {"magnitude": pt(0.6), "unit": "EMU"}},
                    "transform": {"scaleX": 1, "scaleY": 1,
                                  "translateX": pt(0.25), "translateY": pt(0.2),
                                  "unit": "EMU"},
                },
            }
        },
        {"insertText": {"objectId": title_id, "text": section["title"]}},
        {
            "updateTextStyle": {
                "objectId": title_id,
                "style": {
                    "fontSize": {"magnitude": 24, "unit": "PT"},
                    "foregroundColor": {"opaqueColor": {"rgbColor": BRAND_COLOR}},
                    "bold": True,
                },
                "fields": "fontSize,foregroundColor,bold",
            }
        },
    ]

    # Body text — left column if image present, full width otherwise
    body_width = pt(4.0) if image_url else pt(8.5)
    body_text = section["body"] + "\n\n• " + "\n• ".join(section.get("key_points", []))

    requests += [
        {
            "createShape": {
                "objectId": body_id,
                "shapeType": "TEXT_BOX",
                "elementProperties": {
                    "pageObjectId": slide_id,
                    "size": {"width": {"magnitude": body_width, "unit": "EMU"},
                             "height": {"magnitude": pt(4.5), "unit": "EMU"}},
                    "transform": {"scaleX": 1, "scaleY": 1,
                                  "translateX": pt(0.25), "translateY": pt(0.9),
                                  "unit": "EMU"},
                },
            }
        },
        {"insertText": {"objectId": body_id, "text": body_text}},
        {
            "updateTextStyle": {
                "objectId": body_id,
                "style": {
                    "fontSize": {"magnitude": 11, "unit": "PT"},
                    "foregroundColor": {"opaqueColor": {"rgbColor": DARK_COLOR}},
                },
                "fields": "fontSize,foregroundColor",
            }
        },
    ]

    if image_url:
        requests.append({
            "createImage": {
                "objectId": img_id,
                "url": image_url,
                "elementProperties": {
                    "pageObjectId": slide_id,
                    "size": {"width": {"magnitude": pt(4.5), "unit": "EMU"},
                             "height": {"magnitude": pt(4.2), "unit": "EMU"}},
                    "transform": {"scaleX": 1, "scaleY": 1,
                                  "translateX": pt(4.5), "translateY": pt(0.9),
                                  "unit": "EMU"},
                },
            }
        })

    return requests


def create_newsletter_presentation(research: dict, image_paths: list[str]) -> str:
    creds = get_credentials()
    slides_service = build("slides", "v1", credentials=creds)
    drive_service = build("drive", "v3", credentials=creds)

    topic = research["topic"]
    print(f"Creating presentation: {topic}")

    # Create blank presentation
    presentation = slides_service.presentations().create(
        body={"title": f"Newsletter: {topic}"}
    ).execute()
    presentation_id = presentation["presentationId"]

    # Delete the default blank slide
    default_slide_id = presentation["slides"][0]["objectId"]

    # Upload images to Drive for URL access
    image_urls = []
    for i, img_path in enumerate(image_paths):
        if img_path and Path(img_path).exists():
            print(f"Uploading image {i + 1}/{len(image_paths)}: {img_path}")
            url = upload_image(drive_service, img_path)
            image_urls.append(url)
        else:
            image_urls.append(None)

    # Build all slide requests
    all_requests = []
    all_requests.append({"deleteObject": {"objectId": default_slide_id}})
    all_requests += build_title_slide(presentation_id, topic, research["summary"])

    for i, section in enumerate(research.get("sections", [])):
        img_url = image_urls[i] if i < len(image_urls) else None
        all_requests += build_section_slide(i, section, img_url)

    slides_service.presentations().batchUpdate(
        presentationId=presentation_id,
        body={"requests": all_requests},
    ).execute()

    url = f"https://docs.google.com/presentation/d/{presentation_id}/edit"
    print(f"Presentation created: {url}")
    return url


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--research", required=True, help="Path to research JSON")
    parser.add_argument("--images", nargs="*", default=[], help="Infographic PNG paths")
    args = parser.parse_args()

    research = json.loads(Path(args.research).read_text())
    url = create_newsletter_presentation(research, args.images)
    print(f"\nOpen your newsletter: {url}")


if __name__ == "__main__":
    main()
