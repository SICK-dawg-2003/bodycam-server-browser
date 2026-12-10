# Bodycam Server Browser (Zero-Tamper)

A lightweight, external Steamworks lobby browser for **Bodycam** (App ID `2406770`) that displays active P2P matches along with **estimated ping (ms)** and **host region**—without injecting DLLs, modifying game files, or interacting with Easy Anti-Cheat (EAC).

## Features
- **100% EAC-Safe (Zero-Tamper):** Runs as a standalone desktop process communicating solely with your local Steam client via Steamworks IPC (`ISteamMatchmaking`, `ISteamFriends`, `ISteamUtils`). Never touches `Bodycam-Win64-Shipping.exe`.
- **Active Matches Only:** Filters out idle Shooting Range lobbies (`InGame_s == 1`) to mirror the official in-game server list.
- **Host Region & Real-Time Ping Estimation:** Parses Valve Steam Datagram Relay (`P2PPING`) telemetry to identify the host's nearest Valve PoP (`HKG`, `SGP`, `TYO`, `LAX`, `IAD`, `FRA`, etc.) and color-codes rows by latency (`Green <= 90ms`, `Yellow <= 165ms`, `Red > 165ms`).
- **Selectable Ping Origin:** Switch the **Ping From** dropdown to preview latency from different regions (Philippines, Singapore, Japan, South Korea, Australia, US West/East, Canada, Europe/UK, Brazil).
- **Quick Filters & Direct Join:** Filter by **Versus**, **Wingman**, **Hide Full**, **Low-Ping**, or keyword search, and double-click any server row to join directly via `steam://joinlobby/2406770/<lobby_id>`.

## Setup & Usage
1. **Requirements:** Windows 10/11 with **64-bit Python 3.10+** installed and the **Steam** desktop client running and logged in.
2. **Download:** Clone this repository or download `BodycamBrowser.pyw`.
3. **Add `steam_api64.dll`:** Copy an official 64-bit `steam_api64.dll` from any Steamworks game in your Steam library into the same folder as `BodycamBrowser.pyw`. *(Not included in this repository per Valve's Steamworks SDK redistribution terms.)*
4. **Run:** Double-click `BodycamBrowser.pyw` (no terminal window) or run `python BodycamBrowser.pyw`.

## License
MIT License — see `LICENSE` for details.
