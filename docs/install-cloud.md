# Install the plugin on Claude Code cloud

For people who use Claude Code in the browser at [claude.ai/code](https://claude.ai/code). Nothing to install on your computer.

You need:

- a Claude account that can open claude.ai/code
- the read-only data token (a Cloudflare API token with **D1 Read**). Ask the maintainer. Never paste it into a chat.

## 1. Open Plugins

In the left sidebar, click **Plugins**, or go to [claude.ai/plugins](https://claude.ai/plugins).

![Plugins in the left sidebar](images/cloud-01-sidebar-plugins.jpg)

## 2. Add the marketplace and install the plugin

Add the GitHub repository `Chawengburi/skills` as a marketplace, then install **chawengburi** from it.

<!-- TODO: exact clicks + screenshots cloud-02 to cloud-04, from claude.ai/plugins -->

## 3. Create an environment

1. Go to [claude.ai/code](https://claude.ai/code).
2. Under the message box, click **Start from scratch** > **Environments** > **New environment**.

![Environments menu with New environment](images/cloud-05-environments-menu.jpg)

3. In **Name**, type `chawengburi`.
4. Click **Network secrets** to open it. This is where the token goes. (**Network access** is a different setting: leave it on **Limited**.)

![New environment form with Network secrets open](images/cloud-06-new-environment.jpg)

## 4. Add the token as a Network secret

Click **Add secret** and fill in:

| Field | Value |
|---|---|
| Host | `api.cloudflare.com` |
| Secret type | Token |
| Header | `Authorization` (already filled in) |
| Prefix | `Bearer` (already filled in) |
| Token | the token from the maintainer |

![Add secret form](images/cloud-07-add-secret.jpg)

Click **Add secret**, then **Add environment**.

This token is the only thing to set up. Do not put it in **Environment variables**: Claude can read those.

## 5. Check that it works

Start a **new** session with the `chawengburi` environment selected and ask:

> How fresh is the hotel data in the warehouse?

<!-- TODO: screenshot cloud-08, a working answer -->

## If it does not work

| What you see | What to do |
|---|---|
| Claude does not use the `query-warehouse` skill | Check that the plugin is installed (step 2), then start a new session. |
| "The Network secret is missing, or its token is expired" | Check the host and token in step 4 and that the session uses the `chawengburi` environment. Then start a new session. |
