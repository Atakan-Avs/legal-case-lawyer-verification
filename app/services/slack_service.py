import requests

from app.core.config import settings


class SlackService:
    def __init__(self):
        self.webhook_url = settings.slack_webhook_url
        self.enabled = settings.slack_enabled

    def send_manual_review_message(self, task_id: str, baro: str, sicil_no: str) -> None:
        if not self.enabled or not self.webhook_url:
            return

        payload = {
            "text": f"Manual review required for task {task_id}",
            "blocks": [
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": (
                            "*Manual review required*\n"
                            f"*Task ID:* `{task_id}`\n"
                            f"*Baro:* {baro}\n"
                            f"*Sicil No:* {sicil_no}"
                        ),
                    },
                },
                {
                    "type": "actions",
                    "elements": [
                        {
                            "type": "button",
                            "text": {"type": "plain_text", "text": "Approve"},
                            "style": "primary",
                            "action_id": "approve_task",
                            "value": task_id,
                        },
                        {
                            "type": "button",
                            "text": {"type": "plain_text", "text": "Reject"},
                            "style": "danger",
                            "action_id": "reject_task",
                            "value": task_id,
                        },
                    ],
                },
            ],
        }

        response = requests.post(self.webhook_url, json=payload, timeout=30)
        response.raise_for_status()

    def update_interaction_message(self, response_url: str, text: str, blocks: list) -> None:
        if not self.enabled or not response_url:
            return

        payload = {
            "replace_original": True,
            "text": text,
            "blocks": blocks,
        }

        response = requests.post(response_url, json=payload, timeout=30)
        response.raise_for_status()