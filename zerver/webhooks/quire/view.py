"""Incoming webhook integration for Quire (https://quire.io)."""

from django.http import HttpRequest, HttpResponse

from zerver.decorator import webhook_view
from zerver.lib.exceptions import UnsupportedWebhookEventTypeError
from zerver.lib.response import json_success
from zerver.lib.typed_endpoint import JsonBodyPayload, typed_endpoint
from zerver.lib.validator import WildValue, check_int, check_string
from zerver.lib.webhooks.common import (
    OptionalUserSpecifiedTopicStr,
    check_send_webhook_message,
    get_setup_webhook_message,
)
from zerver.models import UserProfile

# Activity type constants from Quire's webhook API.
ACTIVITY_TASK_CREATED = 0
ACTIVITY_TASK_SET_STATE = 2
ACTIVITY_TASK_STATUS_CHANGED = 3
ACTIVITY_TASK_ASSIGNED = 4
ACTIVITY_TASK_DUE_CHANGED = 5
ACTIVITY_TASK_COMMENT = 6
ACTIVITY_TASK_PRIORITY = 7
ACTIVITY_TASK_TAGGED = 8

SUPPORTED_ACTIVITY_TYPES = {
    ACTIVITY_TASK_CREATED,
    ACTIVITY_TASK_SET_STATE,
    ACTIVITY_TASK_STATUS_CHANGED,
    ACTIVITY_TASK_ASSIGNED,
    ACTIVITY_TASK_DUE_CHANGED,
    ACTIVITY_TASK_COMMENT,
    ACTIVITY_TASK_PRIORITY,
    ACTIVITY_TASK_TAGGED,
}

ALL_EVENT_TYPES = [
    "task_created",
    "task_completed",
    "task_reopened",
    "task_assigned",
    "task_status_changed",
    "task_comment_added",
    "task_due_date_changed",
    "task_priority_changed",
    "task_tag_added",
]

TASK_CREATED_TEMPLATE = (
    ":new: **{user}** created task [{task_name}]({task_url}) in **{project}**."
)
TASK_COMPLETED_TEMPLATE = (
    ":check: **{user}** completed task [{task_name}]({task_url})."
)
TASK_REOPENED_TEMPLATE = (
    ":open_book: **{user}** reopened task [{task_name}]({task_url})."
)
TASK_ASSIGNED_TEMPLATE = (
    ":bust_in_silhouette: **{user}** assigned [{task_name}]({task_url})"
    " to **{assignee}**."
)
TASK_STATUS_CHANGED_TEMPLATE = (
    ":arrows_counterclockwise: **{user}** changed the status of"
    " [{task_name}]({task_url}) to **{new_status}**."
)
TASK_COMMENT_TEMPLATE = (
    ":speech_balloon: **{user}** commented on [{task_name}]({task_url}):\n"
    "~~~ quote\n{comment}\n~~~"
)
TASK_DUE_DATE_TEMPLATE = (
    ":calendar: **{user}** set the due date of [{task_name}]({task_url})"
    " to **{due_date}**."
)
TASK_PRIORITY_TEMPLATE = (
    ":red_circle: **{user}** set the priority of [{task_name}]({task_url})"
    " to **{priority}**."
)
TASK_TAG_TEMPLATE = (
    ":label: **{user}** tagged [{task_name}]({task_url}) with `{tag}`."
)

PRIORITY_LABELS = {
    0: "Urgent",
    1: "High",
    2: "Medium",
    3: "Low",
}


def _get_task_url(project_id: str, task_id: int) -> str:
    return f"https://quire.io/w/{project_id}/{task_id}"


def _get_topic(task_name: str, task_id: int) -> str:
    return f"#{task_id} {task_name}"


def _handle_notification(
    payload: WildValue,
) -> tuple[str, str, str] | None:
    """Parse a Quire notification and return (topic, body, event_type).

    Returns None for unsupported activity types.
    """
    data = payload["data"]
    activity_type = data["type"].tame(check_int)

    if activity_type not in SUPPORTED_ACTIVITY_TYPES:
        raise UnsupportedWebhookEventTypeError(str(activity_type))

    what = data["what"]
    task_name = what["name"].tame(check_string)
    task_id = what["id"].tame(check_int)

    who = data["who"]
    user = who["name"].tame(check_string)

    project_id = payload["projectSummary"]["id"].tame(check_string)
    task_url = _get_task_url(project_id, task_id)
    project = project_id

    topic_name = _get_topic(task_name, task_id)

    if activity_type == ACTIVITY_TASK_CREATED:
        body = TASK_CREATED_TEMPLATE.format(
            user=user,
            task_name=task_name,
            task_url=task_url,
            project=project,
        )
        return topic_name, body, "task_created"

    if activity_type == ACTIVITY_TASK_SET_STATE:
        if "value" in data and "value" in data["value"]:
            state_value = data["value"]["value"].tame(check_int)
        else:
            state_value = 0

        if state_value >= 100:
            body = TASK_COMPLETED_TEMPLATE.format(
                user=user, task_name=task_name, task_url=task_url
            )
            return topic_name, body, "task_completed"
        else:
            body = TASK_REOPENED_TEMPLATE.format(
                user=user, task_name=task_name, task_url=task_url
            )
            return topic_name, body, "task_reopened"

    if activity_type == ACTIVITY_TASK_STATUS_CHANGED:
        new_status = "Unknown"
        if "value" in data and "name" in data["value"]:
            new_status = data["value"]["name"].tame(check_string)
        body = TASK_STATUS_CHANGED_TEMPLATE.format(
            user=user,
            task_name=task_name,
            task_url=task_url,
            new_status=new_status,
        )
        return topic_name, body, "task_status_changed"

    if activity_type == ACTIVITY_TASK_ASSIGNED:
        assignee_name = "someone"
        if "value" in data and "name" in data["value"]:
            assignee_name = data["value"]["name"].tame(check_string)
        body = TASK_ASSIGNED_TEMPLATE.format(
            user=user,
            task_name=task_name,
            task_url=task_url,
            assignee=assignee_name,
        )
        return topic_name, body, "task_assigned"

    if activity_type == ACTIVITY_TASK_DUE_CHANGED:
        due_date = "unset"
        if "value" in data and "due" in data["value"]:
            due_date = data["value"]["due"].tame(check_string)
        body = TASK_DUE_DATE_TEMPLATE.format(
            user=user,
            task_name=task_name,
            task_url=task_url,
            due_date=due_date,
        )
        return topic_name, body, "task_due_date_changed"

    if activity_type == ACTIVITY_TASK_COMMENT:
        comment_text = "(no content)"
        if "value" in data and "description" in data["value"]:
            comment_text = data["value"]["description"].tame(check_string)
        body = TASK_COMMENT_TEMPLATE.format(
            user=user,
            task_name=task_name,
            task_url=task_url,
            comment=comment_text,
        )
        return topic_name, body, "task_comment_added"

    if activity_type == ACTIVITY_TASK_PRIORITY:
        priority_val = 2
        if "value" in data and "priority" in data["value"]:
            priority_val = data["value"]["priority"].tame(check_int)
        priority_label = PRIORITY_LABELS.get(priority_val, "Unknown")
        body = TASK_PRIORITY_TEMPLATE.format(
            user=user,
            task_name=task_name,
            task_url=task_url,
            priority=priority_label,
        )
        return topic_name, body, "task_priority_changed"

    # activity_type == ACTIVITY_TASK_TAGGED
    tag = "unknown"
    if "value" in data and "name" in data["value"]:
        tag = data["value"]["name"].tame(check_string)
    body = TASK_TAG_TEMPLATE.format(
        user=user,
        task_name=task_name,
        task_url=task_url,
        tag=tag,
    )
    return topic_name, body, "task_tag_added"


@webhook_view("Quire", all_event_types=ALL_EVENT_TYPES)
@typed_endpoint
def api_quire_webhook(
    request: HttpRequest,
    user_profile: UserProfile,
    *,
    payload: JsonBodyPayload[WildValue],
    user_specified_topic: OptionalUserSpecifiedTopicStr = None,
) -> HttpResponse:
    # Handle system events (token revocation, etc.)
    event_type = payload.get("type")
    if event_type is not None and event_type.tame(check_string) == "system":
        return json_success(request)

    # Handle test/ping payloads from Quire.
    if event_type is not None and event_type.tame(check_string) == "test":
        body = get_setup_webhook_message("Quire")
        check_send_webhook_message(request, user_profile, "Quire", body)
        return json_success(request)

    result = _handle_notification(payload)
    if result is None:
        return json_success(request)

    topic_name, body, event_type_str = result

    if user_specified_topic is not None:
        topic_name = user_specified_topic

    check_send_webhook_message(
        request,
        user_profile,
        topic_name,
        body,
        event_type_str,
    )
    return json_success(request)
