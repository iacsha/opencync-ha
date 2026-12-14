# Cync (OpenCync) for Home Assistant

A drop-in replacement for Home Assistant's built-in **Cync** integration that uses
[OpenCync](https://github.com/iacsha/opencync), a community-maintained continuation of
[pycync](https://github.com/Kinachi249/pycync), instead of pycync.

It uses the same `cync` domain as the built-in integration. Your existing Cync config entry,
devices, entity IDs, automations and dashboards keep working: Home Assistant loads this
version in place of the built-in one.

## Why

pycync has not had a release since 0.6.1, and several fixes are waiting upstream. OpenCync 0.7.0
includes them, among others:

- Bluetooth-only bulbs behind a Wi-Fi hub are created as separate devices and start online.
- Multi-device SYNC and PIPE_SYNC status packets update every device they list.
- An empty or partial status reply no longer marks every device offline (the 30-second
  "unavailable" flapping in home-assistant/core#191002).
- Commands go out through every Wi-Fi-connected hub, and no longer wait forever for the first one.
- Clearer errors for authentication failures.

Since 0.8.0 it also adds what the built-in integration leaves out: Cync wall switches and plugs
appear as switches, and dimmers as lights with brightness only.

See the [OpenCync changelog](https://github.com/iacsha/opencync/blob/main/CHANGELOG.md) for the
full list and credits.

## Install

1. Go to **Settings → Marketplace**, select **Add from link**, enter `iacsha/opencync-ha` and
   select **Add**. (The Marketplace replaced HACS in Home Assistant 2026.11. It asks you to
   connect a GitHub account the first time.)
2. Open **Cync (OpenCync)** in the list, select **Install** and restart Home Assistant.
3. That's it if you already use Cync: the existing entry now runs on OpenCync. Otherwise add it
   under **Settings → Devices & services → Add integration → Cync**.

Home Assistant logs a warning that a custom integration is overriding `cync`. That is expected.

## Going back to the built-in integration

Uninstall **Cync (OpenCync)** in **Settings → Marketplace** and restart. The built-in integration takes over the same
config entry again.

## One connection per Cync account

The Cync server keeps only one live connection per account. Anything else signed in to the same
account, such as a second Home Assistant or a script using pycync or OpenCync, keeps closing
Home Assistant's connection. Devices then flap unavailable and updates only arrive in short
windows between reconnects. Stop the other client, or give it its own Cync account.

## Requirements

Home Assistant 2026.11.0 or newer.

## Reporting problems

Open an issue here for Home Assistant behaviour, or on
[OpenCync](https://github.com/iacsha/opencync/issues) for device and protocol problems. Turn on
debug logging for `opencync` and include the relevant log lines, with your email and tokens
removed.

## Licence and credits

The integration code is derived from the Home Assistant core `cync` integration and is licensed
under the Apache License 2.0 (see `LICENSE.md` and `NOTICE`). OpenCync itself is GPL-3.0-or-later.
Thanks to @Kinachi249 for pycync and the original integration.
