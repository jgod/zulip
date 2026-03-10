# Zulip Quire integration

Get Quire task notifications in Zulip!

{start_tabs}

1. {!create-an-incoming-webhook.md!}

1. {!generate-webhook-url-basic.md!}

1. In Quire, go to your **Organization Settings** and navigate to
   **Developer** > **My Apps** > **Create App** (or use an existing app).

1. Give your app a name (e.g., "Zulip Integration"), and paste the URL
   generated above into the **Webhook URL** field.

1. Set a **Webhook Token** and **Webhook Secret** of your choice.

1. Under **Permissions**, enable at least **Read** access for
   tasks, comments, and projects. Save the app configuration.

1. Your Quire app must **follow** the projects you want to receive
   notifications for. See
   [Quire's webhook documentation](https://quire.io/dev/api/#webhook)
   for details.

{end_tabs}

{!congrats.md!}

![Quire integration](/static/images/integrations/quire/001.png)

{!event-filtering-additional-feature.md!}

### Related documentation

- [Quire webhook API documentation][quire-webhooks]

{!webhooks-url-specification.md!}

[quire-webhooks]: https://quire.io/dev/api/#webhook
