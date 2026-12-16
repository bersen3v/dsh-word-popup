# dsh-word-popup

Hover any English word in DeepSeek Harness → instant Russian translation and a Russian
explanation from a local SQLite dictionary. No tokens, no network on hover.

This is the client half only. The optional local dictionary server and its build tools
live in [`../dict`](../dict/README.md); without them the plugin falls back to an online
translation API. Install instructions: [main README](../README.md).

## Install

```sh
dsh plugin --profile <name> add /path/to/dsh-word-popup
```

The package is a **bundle** (`dsh.bundle.patch` → `cordis.patch.yml`), so installation
selects it in `dsh.profile.bundles` and the plugin shows up on the harness *Plugins* page
with its own on/off switch. Restart the app afterwards: the desktop profile applies
patches only at startup.

Reinstalling over an existing plain dependency does not select the bundle — remove it
first, then add it again:

```sh
dsh plugin --profile <name> remove dsh-word-popup
dsh plugin --profile <name> add /path/to/dsh-word-popup
```

## What it registers

- the hover engine (caret API + CSS Custom Highlight, the page is never rewritten);
- a `plugins.detail.section` card on this bundle's page in *Plugins* with live dictionary
  status. The registration waits for the slot through `ctx.slots.inject`: the Plugins page
  declares its slots only while it is open, so registering at startup throws.
