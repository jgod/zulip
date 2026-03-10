from zerver.lib.test_classes import WebhookTestCase


class QuireHookTests(WebhookTestCase):
    def test_task_created(self) -> None:
        expected_topic_name = "#101 Fix login page bug"
        expected_message = (
            ":new: **John Doe** created task"
            " [Fix login page bug](https://quire.io/w/my-web-app/101)"
            " in **my-web-app**."
        )
        self.check_webhook("task_created", expected_topic_name, expected_message)

    def test_task_completed(self) -> None:
        expected_topic_name = "#101 Fix login page bug"
        expected_message = (
            ":check: **John Doe** completed task"
            " [Fix login page bug](https://quire.io/w/my-web-app/101)."
        )
        self.check_webhook("task_completed", expected_topic_name, expected_message)

    def test_task_reopened(self) -> None:
        expected_topic_name = "#101 Fix login page bug"
        expected_message = (
            ":open_book: **John Doe** reopened task"
            " [Fix login page bug](https://quire.io/w/my-web-app/101)."
        )
        self.check_webhook("task_reopened", expected_topic_name, expected_message)

    def test_task_assigned(self) -> None:
        expected_topic_name = "#101 Fix login page bug"
        expected_message = (
            ":bust_in_silhouette: **John Doe** assigned"
            " [Fix login page bug](https://quire.io/w/my-web-app/101)"
            " to **Jane Smith**."
        )
        self.check_webhook("task_assigned", expected_topic_name, expected_message)

    def test_task_comment_added(self) -> None:
        expected_topic_name = "#101 Fix login page bug"
        expected_message = (
            ":speech_balloon: **Jane Smith** commented on"
            " [Fix login page bug](https://quire.io/w/my-web-app/101):\n"
            "~~~ quote\n"
            "Found the root cause \u2014 it's a session cookie issue.\n"
            "~~~"
        )
        self.check_webhook("task_comment_added", expected_topic_name, expected_message)

    def test_task_status_changed(self) -> None:
        expected_topic_name = "#101 Fix login page bug"
        expected_message = (
            ":arrows_counterclockwise: **John Doe** changed the status of"
            " [Fix login page bug](https://quire.io/w/my-web-app/101)"
            " to **In Progress**."
        )
        self.check_webhook("task_status_changed", expected_topic_name, expected_message)

    def test_task_priority_changed(self) -> None:
        expected_topic_name = "#101 Fix login page bug"
        expected_message = (
            ":red_circle: **John Doe** set the priority of"
            " [Fix login page bug](https://quire.io/w/my-web-app/101)"
            " to **High**."
        )
        self.check_webhook("task_priority_changed", expected_topic_name, expected_message)

    def test_task_due_date_changed(self) -> None:
        expected_topic_name = "#101 Fix login page bug"
        expected_message = (
            ":calendar: **John Doe** set the due date of"
            " [Fix login page bug](https://quire.io/w/my-web-app/101)"
            " to **2026-03-15**."
        )
        self.check_webhook("task_due_date_changed", expected_topic_name, expected_message)

    def test_task_tag_added(self) -> None:
        expected_topic_name = "#101 Fix login page bug"
        expected_message = (
            ":label: **John Doe** tagged"
            " [Fix login page bug](https://quire.io/w/my-web-app/101)"
            " with `bug`."
        )
        self.check_webhook("task_tag_added", expected_topic_name, expected_message)

    def test_system_event_ignored(self) -> None:
        payload = self.get_body("test_webhook")
        # Reuse an existing fixture but override to system type.
        result = self.client_post(
            self.url,
            '{"type": "system", "token": "t", "secret": "s",'
            ' "data": {"type": "token-revocation", "token": "rt"}}',
            content_type="application/json",
        )
        self.assert_json_success(result)

    def test_test_webhook(self) -> None:
        expected_topic_name = "Quire"
        expected_message = "Quire webhook has been successfully configured."
        self.check_webhook("test_webhook", expected_topic_name, expected_message)
