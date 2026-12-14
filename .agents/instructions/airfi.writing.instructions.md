---
name: "Airfi Writing"
description: "Verbs for devices and software in documentation, UI text, docstrings and log messages"
applyTo: "README.md, docs/**, custom_components/airfi_home/**"
paths:
  - "README.md"
  - "docs/**"
  - "custom_components/airfi_home/**"
---

# Airfi Writing Instructions

Text about the unit, the integration and servers uses everyday words that are also exact: neither a device that behaves
like a person nor protocol language the reader has to look up.

- ❌ Devices and software do not ask, answer, talk, speak, tell, hear, want or know.
- ✅ They connect, request, send, read, report, respond, show and find: "the unit does not respond", "the integration
  requests the version number", "the unit uses Modbus TCP".
- ✅ "Ask" is right where a person gets a question on the screen: "Home Assistant asks whether to uninstall Airfi".
- ✅ In UI text and `docs/user/`, say what happened and what the reader can do. A technical term stays only when the
  reader needs it, such as an IP address or a Modbus ID to type in; multicast, sockets and payloads do not belong in
  UI text.
- ✅ When the exact word is not an everyday one, choose the plainest word that is still true, rather than a metaphor.

The verb lists are for English. A translation uses the word that is usual for devices in its own language, so "laite ei
vastaa", "enheten svarar inte" and "urządzenie nie odpowiada" are right.
