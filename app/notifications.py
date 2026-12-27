"""Notification hooks: mock by default, real keys plug in via env.

By default NOTHING external is called - we only log. To go real:
  1. Set NOTIFICATIONS_ENABLED=true
  2. Set SLACK_WEBHOOK_URL (Slack incoming webhook) and/or HUBSPOT_API_KEY
REAL ME: replace the HubSpot stub with a POST to
https://api.hubapi.com/crm/v3/objects/contacts with the Bearer token.
"""

import logging

import httpx

logger = logging.getLogger("lead_api.notifications")


def _send_slack(settings, lead) -> None:
    if not settings.slack_webhook_url:
        logger.info("slack skipped (no SLACK_WEBHOOK_URL) lead_id=%s", lead.id)
        return
    text = (
        f"New {lead.route} lead: {lead.name} ({lead.title}) at {lead.company} "
        f"- score {lead.score}/100 - {lead.email}"
    )
    try:
        httpx.post(settings.slack_webhook_url, json={"text": text}, timeout=5)
    except httpx.HTTPError:
        logger.exception("slack notification failed lead_id=%s", lead.id)


def _sync_hubspot(settings, lead) -> None:
    if not settings.hubspot_api_key:
        logger.info("hubspot skipped (no HUBSPOT_API_KEY) lead_id=%s", lead.id)
        return
    # REAL ME: create/update the HubSpot contact here with settings.hubspot_api_key.
    logger.info("hubspot sync stub lead_id=%s email=%s", lead.id, lead.email)


def notify_new_lead(settings, lead) -> None:
    """Run in a BackgroundTask so the webhook response stays fast."""
    if not settings.notifications_enabled:
        logger.info(
            "mock notification lead_id=%s route=%s score=%s (notifications disabled)",
            lead.id, lead.route, lead.score,
        )
        return
    if lead.route == "sales":
        _send_slack(settings, lead)
    _sync_hubspot(settings, lead)
