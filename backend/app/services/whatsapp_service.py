"""Optional Meta WhatsApp Business Cloud API integration (server-side only)."""

import httpx

from app.config import Settings
from app.models.kundli import WhatsAppSendRequest


class WhatsAppNotConfiguredError(Exception):
    """Raised when official WhatsApp Business API is not configured."""


async def send_kundli_via_whatsapp_business_api(
    payload: WhatsAppSendRequest,
    pdf_bytes: bytes,
    filename: str,
    person_name: str,
    settings: Settings,
) -> dict:
    """Upload PDF media and send a template message using Meta WhatsApp Business Cloud API.

    Access tokens remain strictly on the server and are never sent to the frontend.
    """
    if not (
        settings.whatsapp_api_enabled
        and settings.whatsapp_phone_number_id
        and settings.whatsapp_access_token
        and settings.whatsapp_template_name
    ):
        raise WhatsAppNotConfiguredError(
            "Official Meta WhatsApp Business API is not configured. Use browser share or download-and-attach instead."
        )

    if not payload.recipient_consent_confirmed:
        raise ValueError("Recipient consent must be confirmed before sending via WhatsApp Business API.")

    base_url = f"https://graph.facebook.com/{settings.whatsapp_api_version}/{settings.whatsapp_phone_number_id}"
    headers = {"Authorization": f"Bearer {settings.whatsapp_access_token}"}

    async with httpx.AsyncClient(timeout=20.0) as client:
        # Step 1: Upload PDF to Meta media endpoint
        media_resp = await client.post(
            f"{base_url}/media",
            headers=headers,
            data={"messaging_product": "whatsapp", "type": "application/pdf"},
            files={"file": (filename, pdf_bytes, "application/pdf")},
        )
        media_resp.raise_for_status()
        media_id = media_resp.json().get("id")
        if not media_id:
            raise RuntimeError("WhatsApp media upload did not return a media ID.")

        # Step 2: Send approved document template message
        msg_body = {
            "messaging_product": "whatsapp",
            "to": payload.recipient_phone.lstrip("+"),
            "type": "template",
            "template": {
                "name": settings.whatsapp_template_name,
                "language": {"code": "en"},
                "components": [
                    {
                        "type": "header",
                        "parameters": [
                            {
                                "type": "document",
                                "document": {"id": media_id, "filename": filename},
                            }
                        ],
                    },
                    {
                        "type": "body",
                        "parameters": [{"type": "text", "text": person_name}],
                    },
                ],
            },
        }
        send_resp = await client.post(
            f"{base_url}/messages",
            headers={**headers, "Content-Type": "application/json"},
            json=msg_body,
        )
        send_resp.raise_for_status()
        result = send_resp.json()

    return {
        "status": "sent",
        "method": "whatsapp_business_cloud_api",
        "message_id": (result.get("messages") or [{}])[0].get("id"),
    }
