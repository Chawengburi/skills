# Install the plugin on Claude Code cloud

For people who use Claude Code in the browser at [claude.ai/code](https://claude.ai/code). Nothing to install on your computer.

You need:

- a Claude account that can open claude.ai/code
- the read-only data token (a Cloudflare API token with **D1 Read**). Ask the maintainer. Never paste it into a chat.

## 1. Open Plugins

In the left sidebar, click **Plugins**, or go to [claude.ai/plugins](https://claude.ai/plugins).

![Plugins in the left sidebar](images/cloud-01-sidebar-plugins.jpg)

## 2. Add the marketplace and install the plugin

1. Click **Add** > **Add marketplace**.
2. In **URL**, enter `Chawengburi/skills`. Turn **Sync automatically** on, so new versions arrive by themselves.
3. Click **Sync**.
4. Install **chawengburi** from the new marketplace.

## 3. Open your default environment

1. Go to [claude.ai/code](https://claude.ai/code).
2. Under the message box, click **Start from scratch** > **Environments**.
3. Hover over **Auto** and click the settings icon (the gear).

   <img src="images/cloud-05-auto-settings.jpg" alt="Environments menu with the settings icon next to Auto" width="400">

4. **Edit cloud environment** opens. Click **Network secrets** > **Add secret**. (**Network access** is a different setting: leave it on **Limited**.)

   <img src="images/cloud-06-edit-cloud-environment.jpg" alt="Edit cloud environment form" width="400">

## 4. Add the token as a Network secret

Fill in:

| Field | Value |
|---|---|
| Secret type | Bearer |
| Allowed websites | `api.cloudflare.com` |
| Path prefixes | leave empty |
| Header name | `Authorization` (already filled in) |
| Prefix | `Bearer` (already filled in) |
| Value | the token from the maintainer |

<img src="images/cloud-07-add-network-secret.jpg" alt="Add secret form" width="400">

Paste only the token, without the word "Bearer".

Some screens use other names: **Host** is Allowed websites, **Token** is the Bearer secret type, and the **Token** box is Value.

Click **Add secret**, then **Save changes**.

This token is the only thing to set up. Do not put it in **Environment variables**: Claude can read those.

## 5. Check that it works

1. Go to [claude.ai/code](https://claude.ai/code) and start a **new** session.
2. Under the message box, click **Start from scratch** > **Environments** and check that **Auto** is selected.
3. Ask:

   > How fresh is the hotel data in the warehouse?

Claude should answer with the date and time the data was last built.

## If it does not work

| What you see | What to do |
|---|---|
| Claude does not use the `query-warehouse` skill | Check that the plugin is installed (step 2), then start a new session. |
| "The Network secret is missing, or its token is expired" | Check the website and token in step 4 and that the session uses the **Auto** environment. Then start a new session. |
