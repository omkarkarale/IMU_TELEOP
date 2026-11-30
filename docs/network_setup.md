# Network Setup & Security Guide

## 1. Network Topology
* **PC to Robot:** Direct Gigabit Ethernet cable (typically on subnet `192.168.1.x` or `10.0.0.x`).
* **Phone to PC:** High-bandwidth 5 GHz local Wi-Fi on the same local area network.

## 2. WebSocket Configuration
* **Default Port:** `8765` (configured in `config/network.yaml`).
* **Authentication:** Handshake headers require `Authorization: Bearer <token>` or `X-Teleop-Token: <token>`.
* **Heartbeat & Watchdog:** 200 ms timeout on motion input.
