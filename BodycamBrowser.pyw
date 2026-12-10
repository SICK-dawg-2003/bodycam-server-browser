import ctypes
import os
import re
import sys
import time
import webbrowser
import tkinter as tk
from tkinter import ttk, messagebox

APP_ID = 2406770
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
APPID_PATH = os.path.join(BASE_DIR, "steam_appid.txt")
DLL_PATH = os.path.join(BASE_DIR, "steam_api64.dll")

if not os.path.exists(APPID_PATH):
    with open(APPID_PATH, "w", encoding="utf-8") as f:
        f.write(str(APP_ID))

os.chdir(BASE_DIR)
os.environ["SteamAppId"] = str(APP_ID)
os.environ["SteamGameId"] = str(APP_ID)

POP_NAMES = {
    "hkg": "Hong Kong (Asia)",
    "sgp": "Singapore (Asia)",
    "twp": "Taipei (Asia)",
    "seo": "Seoul (Asia)",
    "tyo": "Tokyo (Asia)",
    "osa": "Osaka (Asia)",
    "maa": "Chennai (India)",
    "bom": "Mumbai (India)",
    "dxb": "Dubai (Middle East)",
    "syd": "Sydney (Oceania)",
    "gum": "Guam (Oceania)",
    "lax": "Los Angeles (US West)",
    "sea": "Seattle (US West)",
    "sjc": "San Jose (US West)",
    "ord": "Chicago (US Central)",
    "dfw": "Dallas (US Central)",
    "iad": "Virginia (US East)",
    "atl": "Atlanta (US East)",
    "gru": "Sao Paulo (South America)",
    "lhr": "London (Europe)",
    "fra": "Frankfurt (Europe)",
    "ams": "Amsterdam (Europe)",
    "par": "Paris (Europe)",
    "mad": "Madrid (Europe)",
    "vie": "Vienna (Europe)",
    "waw": "Warsaw (Europe)",
    "sto": "Stockholm (Europe)",
    "hel": "Helsinki (Europe)",
    "jnb": "Johannesburg (Africa)",
}

# Origin country -> approximate RTT (ms) to Valve PoPs
ORIGIN_PROFILES = {
    "Philippines (PH)": {
        "hkg": 25, "twp": 30, "sgp": 45, "seo": 55, "gum": 55, "tyo": 60, "osa": 65,
        "maa": 85, "bom": 95, "syd": 120, "dxb": 125, "sea": 160, "lax": 165, "sjc": 165,
        "ord": 200, "dfw": 205, "fra": 210, "ams": 210, "lhr": 215, "par": 215,
        "atl": 220, "iad": 225, "jnb": 240, "gru": 310,
    },
    "Singapore (SG)": {
        "sgp": 8, "hkg": 35, "maa": 40, "bom": 55, "twp": 55, "tyo": 70, "seo": 75,
        "syd": 95, "dxb": 90, "fra": 165, "lhr": 170, "lax": 180, "sea": 175, "iad": 225,
    },
    "Japan (JP)": {
        "tyo": 10, "osa": 15, "seo": 32, "twp": 40, "hkg": 50, "gum": 45, "sgp": 70,
        "sea": 105, "sjc": 110, "lax": 115, "syd": 115, "ord": 150, "iad": 165, "fra": 210,
    },
    "South Korea (KR)": {
        "seo": 10, "tyo": 32, "osa": 35, "twp": 38, "hkg": 45, "sgp": 75,
        "sea": 115, "lax": 125, "syd": 125, "iad": 175, "fra": 205,
    },
    "Australia (AU)": {
        "syd": 15, "sgp": 95, "gum": 85, "tyo": 115, "hkg": 120, "lax": 145, "sea": 155,
        "iad": 200, "lhr": 245, "fra": 250,
    },
    "US West (US-W)": {
        "lax": 12, "sjc": 15, "sea": 22, "dfw": 42, "ord": 55, "iad": 68, "atl": 65,
        "tyo": 115, "seo": 125, "syd": 145, "lhr": 140, "fra": 150, "hkg": 165,
    },
    "US East (US-E)": {
        "iad": 12, "atl": 22, "ord": 28, "dfw": 40, "lax": 68, "sea": 72,
        "lhr": 80, "par": 88, "ams": 88, "fra": 92, "gru": 125, "tyo": 165,
    },
    "Canada (CA)": {
        "sea": 25, "ord": 28, "iad": 32, "sjc": 35, "lax": 40, "lhr": 85, "fra": 95,
        "tyo": 120, "hkg": 165,
    },
    "Europe / UK (EU)": {
        "fra": 12, "ams": 14, "par": 15, "lhr": 18, "vie": 22, "waw": 26, "mad": 30,
        "sto": 32, "hel": 36, "iad": 85, "dxb": 115, "sgp": 165, "hkg": 210,
    },
    "Brazil (BR)": {
        "gru": 12, "iad": 120, "atl": 125, "dfw": 135, "lax": 160, "mad": 185, "lhr": 195, "fra": 205,
    },
}

COUNTRY_TO_PROFILE = {
    "PH": "Philippines (PH)",
    "SG": "Singapore (SG)",
    "MY": "Singapore (SG)",
    "ID": "Singapore (SG)",
    "TH": "Singapore (SG)",
    "VN": "Singapore (SG)",
    "JP": "Japan (JP)",
    "KR": "South Korea (KR)",
    "AU": "Australia (AU)",
    "NZ": "Australia (AU)",
    "US": "US West (US-W)",
    "CA": "Canada (CA)",
    "GB": "Europe / UK (EU)",
    "DE": "Europe / UK (EU)",
    "FR": "Europe / UK (EU)",
    "NL": "Europe / UK (EU)",
    "BR": "Brazil (BR)",
}


def parse_p2pping(p2pping: str, origin_name: str = "Philippines (PH)") -> tuple[str, int | None, str]:
    if not p2pping:
        return ("Unknown", None, "unknown")

    entries = []
    for part in p2pping.split(","):
        m = re.match(r"^([a-zA-Z]+)\d*=(\d+)", part.strip())
        if m:
            pop = m.group(1).lower()
            host_ms = int(m.group(2))
            entries.append((host_ms, pop))

    if not entries:
        return ("Unknown", None, "unknown")

    entries.sort(key=lambda x: x[0])
    best_host_ms, best_pop = entries[0]
    pop_label = POP_NAMES.get(best_pop, best_pop.upper())
    profile = ORIGIN_PROFILES.get(origin_name, ORIGIN_PROFILES["Philippines (PH)"])

    best_est = None
    for host_ms, pop in entries:
        if pop in profile:
            est = host_ms + profile[pop]
            if best_est is None or est < best_est:
                best_est = est
    if best_est is None:
        best_est = best_host_ms + 190

    if best_est <= 90:
        tag = "green"
    elif best_est <= 165:
        tag = "yellow"
    else:
        tag = "red"

    return (f"{best_pop.upper()} — {pop_label}", best_est, tag)


class SteamMatchmakingClient:
    MM_VERSIONS = [b"SteamMatchMaking009"]
    UTILS_VERSIONS = [b"SteamUtils010", b"SteamUtils009"]
    FRIENDS_VERSIONS = [b"SteamFriends017", b"SteamFriends016", b"SteamFriends015"]
    USER_VERSIONS = [b"SteamUser023", b"SteamUser021", b"SteamUser020"]

    def __init__(self, dll_path: str = DLL_PATH):
        if not os.path.exists(dll_path):
            raise FileNotFoundError(f"Could not find '{dll_path}'.")
        self.lib = ctypes.CDLL(dll_path)
        self._bind_functions()
        self._init_steam()

        self.mm = self._find_interface(self.lib.SteamInternal_FindOrCreateUserInterface, self.MM_VERSIONS)
        self.utils = self._find_interface(self.lib.SteamInternal_FindOrCreateUserInterface, self.UTILS_VERSIONS)
        self.friends = self._find_interface(self.lib.SteamInternal_FindOrCreateUserInterface, self.FRIENDS_VERSIONS)
        self.user = self._find_interface(self.lib.SteamInternal_FindOrCreateUserInterface, self.USER_VERSIONS)
        if not self.mm:
            raise RuntimeError("Failed to acquire ISteamMatchmaking interface.")

        self.my_steam_id = 0
        if self.user and hasattr(self.lib, "SteamAPI_ISteamUser_GetSteamID"):
            self.my_steam_id = self.lib.SteamAPI_ISteamUser_GetSteamID(self.user)

    def _init_steam(self):
        L = self.lib
        if hasattr(L, "SteamAPI_InitFlat"):
            err_buf = ctypes.create_string_buffer(1024)
            L.SteamAPI_InitFlat.argtypes = [ctypes.c_char_p]
            L.SteamAPI_InitFlat.restype = ctypes.c_int
            res = L.SteamAPI_InitFlat(err_buf)
            if res != 0:
                msg = err_buf.value.decode("utf-8", errors="ignore") or f"Error code {res}"
                raise RuntimeError(f"SteamAPI_InitFlat failed: {msg}")
            return

        if hasattr(L, "SteamInternal_SteamAPI_Init"):
            err_buf = ctypes.create_string_buffer(1024)
            L.SteamInternal_SteamAPI_Init.argtypes = [ctypes.c_char_p, ctypes.c_void_p]
            L.SteamInternal_SteamAPI_Init.restype = ctypes.c_int
            res = L.SteamInternal_SteamAPI_Init(err_buf, None)
            if res != 0:
                msg = err_buf.value.decode("utf-8", errors="ignore") or f"Error code {res}"
                raise RuntimeError(f"SteamInternal_SteamAPI_Init failed: {msg}")
            return

        raise RuntimeError("No supported SteamAPI init export found in steam_api64.dll.")

    def _find_interface(self, fn, versions):
        h_user = self.lib.SteamAPI_GetHSteamUser()
        for ver in versions:
            ptr = fn(h_user, ver)
            if ptr:
                return ptr
        return None

    def _bind_functions(self):
        L = self.lib
        L.SteamAPI_Shutdown.restype = None
        L.SteamAPI_RunCallbacks.restype = None
        L.SteamAPI_GetHSteamUser.restype = ctypes.c_int32

        L.SteamInternal_FindOrCreateUserInterface.argtypes = [ctypes.c_int32, ctypes.c_char_p]
        L.SteamInternal_FindOrCreateUserInterface.restype = ctypes.c_void_p

        if hasattr(L, "SteamAPI_ISteamUser_GetSteamID"):
            L.SteamAPI_ISteamUser_GetSteamID.argtypes = [ctypes.c_void_p]
            L.SteamAPI_ISteamUser_GetSteamID.restype = ctypes.c_uint64

        L.SteamAPI_ISteamUtils_GetIPCountry.argtypes = [ctypes.c_void_p]
        L.SteamAPI_ISteamUtils_GetIPCountry.restype = ctypes.c_char_p
        L.SteamAPI_ISteamUtils_IsAPICallCompleted.argtypes = [
            ctypes.c_void_p,
            ctypes.c_uint64,
            ctypes.POINTER(ctypes.c_bool),
        ]
        L.SteamAPI_ISteamUtils_IsAPICallCompleted.restype = ctypes.c_bool

        L.SteamAPI_ISteamFriends_GetFriendPersonaName.argtypes = [ctypes.c_void_p, ctypes.c_uint64]
        L.SteamAPI_ISteamFriends_GetFriendPersonaName.restype = ctypes.c_char_p
        L.SteamAPI_ISteamFriends_RequestUserInformation.argtypes = [ctypes.c_void_p, ctypes.c_uint64, ctypes.c_bool]
        L.SteamAPI_ISteamFriends_RequestUserInformation.restype = ctypes.c_bool

        L.SteamAPI_ISteamMatchmaking_AddRequestLobbyListStringFilter.argtypes = [
            ctypes.c_void_p,
            ctypes.c_char_p,
            ctypes.c_char_p,
            ctypes.c_int,
        ]
        L.SteamAPI_ISteamMatchmaking_AddRequestLobbyListDistanceFilter.argtypes = [ctypes.c_void_p, ctypes.c_int]
        L.SteamAPI_ISteamMatchmaking_AddRequestLobbyListResultCountFilter.argtypes = [ctypes.c_void_p, ctypes.c_int]
        L.SteamAPI_ISteamMatchmaking_RequestLobbyList.argtypes = [ctypes.c_void_p]
        L.SteamAPI_ISteamMatchmaking_RequestLobbyList.restype = ctypes.c_uint64

        L.SteamAPI_ISteamMatchmaking_RequestLobbyData.argtypes = [ctypes.c_void_p, ctypes.c_uint64]
        L.SteamAPI_ISteamMatchmaking_RequestLobbyData.restype = ctypes.c_bool

        L.SteamAPI_ISteamMatchmaking_GetLobbyByIndex.argtypes = [ctypes.c_void_p, ctypes.c_int]
        L.SteamAPI_ISteamMatchmaking_GetLobbyByIndex.restype = ctypes.c_uint64

        L.SteamAPI_ISteamMatchmaking_GetLobbyOwner.argtypes = [ctypes.c_void_p, ctypes.c_uint64]
        L.SteamAPI_ISteamMatchmaking_GetLobbyOwner.restype = ctypes.c_uint64

        L.SteamAPI_ISteamMatchmaking_GetNumLobbyMembers.argtypes = [ctypes.c_void_p, ctypes.c_uint64]
        L.SteamAPI_ISteamMatchmaking_GetNumLobbyMembers.restype = ctypes.c_int

        L.SteamAPI_ISteamMatchmaking_GetLobbyMemberLimit.argtypes = [ctypes.c_void_p, ctypes.c_uint64]
        L.SteamAPI_ISteamMatchmaking_GetLobbyMemberLimit.restype = ctypes.c_int

        L.SteamAPI_ISteamMatchmaking_GetLobbyDataCount.argtypes = [ctypes.c_void_p, ctypes.c_uint64]
        L.SteamAPI_ISteamMatchmaking_GetLobbyDataCount.restype = ctypes.c_int

        L.SteamAPI_ISteamMatchmaking_GetLobbyDataByIndex.argtypes = [
            ctypes.c_void_p,
            ctypes.c_uint64,
            ctypes.c_int,
            ctypes.c_char_p,
            ctypes.c_int,
            ctypes.c_char_p,
            ctypes.c_int,
        ]
        L.SteamAPI_ISteamMatchmaking_GetLobbyDataByIndex.restype = ctypes.c_bool

    def get_my_country(self) -> str:
        if self.utils:
            raw = self.lib.SteamAPI_ISteamUtils_GetIPCountry(self.utils)
            if raw:
                cc = raw.decode("utf-8", errors="ignore").strip().upper()
                if len(cc) == 2:
                    return cc
        return "PH"

    def fetch_lobbies(self, only_active_matches: bool = True, max_results: int = 250, timeout_sec: float = 8.0) -> list[dict]:
        # Server-side Steamworks filters (exact same filters Bodycam's server browser uses)
        if only_active_matches:
            # 0 = k_ELobbyComparisonEqual
            self.lib.SteamAPI_ISteamMatchmaking_AddRequestLobbyListStringFilter(self.mm, b"InGame_s", b"1", 0)
            self.lib.SteamAPI_ISteamMatchmaking_AddRequestLobbyListStringFilter(self.mm, b"LOCKED_LOBBY_b", b"false", 0)

        self.lib.SteamAPI_ISteamMatchmaking_AddRequestLobbyListResultCountFilter(self.mm, max_results)
        self.lib.SteamAPI_ISteamMatchmaking_AddRequestLobbyListDistanceFilter(self.mm, 3)  # Worldwide

        call_handle = self.lib.SteamAPI_ISteamMatchmaking_RequestLobbyList(self.mm)
        if not call_handle:
            return []

        failed = ctypes.c_bool(False)
        deadline = time.time() + timeout_sec

        while time.time() < deadline:
            self.lib.SteamAPI_RunCallbacks()
            if self.utils and self.lib.SteamAPI_ISteamUtils_IsAPICallCompleted(
                self.utils, call_handle, ctypes.byref(failed)
            ):
                break
            time.sleep(0.05)

        for _ in range(5):
            self.lib.SteamAPI_RunCallbacks()
            time.sleep(0.02)

        lobby_ids = []
        for idx in range(max_results):
            lobby_id = self.lib.SteamAPI_ISteamMatchmaking_GetLobbyByIndex(self.mm, idx)
            if not lobby_id:
                break
            lobby_ids.append(lobby_id)
            self.lib.SteamAPI_ISteamMatchmaking_RequestLobbyData(self.mm, lobby_id)
            owner_id = self.lib.SteamAPI_ISteamMatchmaking_GetLobbyOwner(self.mm, lobby_id)
            if owner_id and self.friends:
                self.lib.SteamAPI_ISteamFriends_RequestUserInformation(self.friends, owner_id, True)

        for _ in range(20):
            self.lib.SteamAPI_RunCallbacks()
            time.sleep(0.03)

        lobbies = []
        for lobby_id in lobby_ids:
            meta = self._read_all_lobby_data(lobby_id)
            members = self.lib.SteamAPI_ISteamMatchmaking_GetNumLobbyMembers(self.mm, lobby_id)
            limit = self.lib.SteamAPI_ISteamMatchmaking_GetLobbyMemberLimit(self.mm, lobby_id)
            owner_id = self.lib.SteamAPI_ISteamMatchmaking_GetLobbyOwner(self.mm, lobby_id)
            owner_name = ""
            if owner_id and self.friends:
                raw_name = self.lib.SteamAPI_ISteamFriends_GetFriendPersonaName(self.friends, owner_id)
                if raw_name:
                    owner_name = raw_name.decode("utf-8", errors="ignore").strip()
                    if owner_name in ("[unknown]", ""):
                        owner_name = ""

            lobbies.append({
                "lobby_id": lobby_id,
                "owner_id": owner_id,
                "owner_name": owner_name,
                "members": members,
                "limit": limit,
                "meta": meta,
            })
        return lobbies

    def _read_all_lobby_data(self, lobby_id: int) -> dict[str, str]:
        data = {}
        count = self.lib.SteamAPI_ISteamMatchmaking_GetLobbyDataCount(self.mm, lobby_id)
        key_buf = ctypes.create_string_buffer(256)
        val_buf = ctypes.create_string_buffer(8192)
        for i in range(count):
            ok = self.lib.SteamAPI_ISteamMatchmaking_GetLobbyDataByIndex(
                self.mm, lobby_id, i, key_buf, 256, val_buf, 8192
            )
            if ok:
                k = key_buf.value.decode("utf-8", errors="ignore")
                v = val_buf.value.decode("utf-8", errors="ignore")
                data[k] = v
        return data

    def shutdown(self):
        self.lib.SteamAPI_Shutdown()


class LobbyBrowserApp:
    def __init__(self, root: tk.Tk, steam: SteamMatchmakingClient):
        self.root = root
        self.steam = steam
        self.my_country = self.steam.get_my_country()
        self.all_lobbies: list[dict] = []

        self.root.title("Bodycam Server Browser")
        self.root.geometry("1120x620")
        self.root.configure(bg="#141414")

        self._build_ui()
        self.refresh()

    def _build_ui(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Treeview",
            background="#1e1e1e",
            foreground="#e6e6e6",
            fieldbackground="#1e1e1e",
            rowheight=26,
            font=("Consolas", 10),
        )
        style.configure(
            "Treeview.Heading",
            background="#2b1717",
            foreground="#ff6b6b",
            font=("Consolas", 10, "bold"),
        )

        top = tk.Frame(self.root, bg="#141414", pady=8, padx=10)
        top.pack(fill=tk.X)

        tk.Button(
            top,
            text="↻ Refresh Servers",
            command=self.refresh,
            bg="#8b2626",
            fg="white",
            font=("Consolas", 10, "bold"),
            relief=tk.FLAT,
            padx=12,
            pady=4,
        ).pack(side=tk.LEFT)

        self.only_active_var = tk.BooleanVar(value=True)
        tk.Checkbutton(
            top,
            text="Only Active Matches (Hide Idle Lobbies)",
            variable=self.only_active_var,
            command=self.refresh,
            bg="#141414",
            fg="#e6e6e6",
            selectcolor="#2b2b2b",
            activebackground="#141414",
            activeforeground="white",
            font=("Consolas", 10),
        ).pack(side=tk.LEFT, padx=14)

        self.only_close_var = tk.BooleanVar(value=False)
        tk.Checkbutton(
            top,
            text="Only Low-Ping (< 165ms)",
            variable=self.only_close_var,
            command=self._render_table,
            bg="#141414",
            fg="#e6e6e6",
            selectcolor="#2b2b2b",
            activebackground="#141414",
            activeforeground="white",
            font=("Consolas", 10),
        ).pack(side=tk.LEFT, padx=10)

        self.hide_full_var = tk.BooleanVar(value=True)
        tk.Checkbutton(
            top,
            text="Hide Full",
            variable=self.hide_full_var,
            command=self._render_table,
            bg="#141414",
            fg="#e6e6e6",
            selectcolor="#2b2b2b",
            activebackground="#141414",
            activeforeground="white",
            font=("Consolas", 10),
        ).pack(side=tk.LEFT, padx=10)
        self.only_versus_var = tk.BooleanVar(value=False)
        tk.Checkbutton(
            top,
            text="Versus",
            variable=self.only_versus_var,
            command=self._render_table,
            bg="#141414",
            fg="#66d9ff",
            selectcolor="#2b2b2b",
            activebackground="#141414",
            activeforeground="white",
            font=("Consolas", 10, "bold"),
        ).pack(side=tk.LEFT, padx=6)

        self.only_wingman_var = tk.BooleanVar(value=False)
        tk.Checkbutton(
            top,
            text="Wingman",
            variable=self.only_wingman_var,
            command=self._render_table,
            bg="#141414",
            fg="#66d9ff",
            selectcolor="#2b2b2b",
            activebackground="#141414",
            activeforeground="white",
            font=("Consolas", 10, "bold"),
        ).pack(side=tk.LEFT, padx=6)

        tk.Label(top, text="Ping From:", bg="#141414", fg="#aaaaaa", font=("Consolas", 10)).pack(side=tk.LEFT, padx=(12, 4))
        default_profile = COUNTRY_TO_PROFILE.get(self.my_country, "Philippines (PH)")
        self.origin_var = tk.StringVar(value=default_profile)
        origin_box = ttk.Combobox(
            top,
            textvariable=self.origin_var,
            values=list(ORIGIN_PROFILES.keys()),
            state="readonly",
            width=18,
            font=("Consolas", 9),
        )
        origin_box.pack(side=tk.LEFT, padx=(0, 6))
        origin_box.bind("<<ComboboxSelected>>", lambda *_: self._render_table())

        tk.Label(top, text="Search:", bg="#141414", fg="#aaaaaa", font=("Consolas", 10)).pack(side=tk.LEFT, padx=(8, 4))
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._render_table())
        tk.Entry(
            top,
            textvariable=self.search_var,
            bg="#262626",
            fg="white",
            insertbackground="white",
            relief=tk.FLAT,
            width=16,
            font=("Consolas", 10),
        ).pack(side=tk.LEFT)

        self.status_lbl = tk.Label(top, text="Ready", bg="#141414", fg="#aaaaaa", font=("Consolas", 10))
        self.status_lbl.pack(side=tk.RIGHT)

        cols = ("server", "players", "mode", "map", "bot", "ping", "region")
        self.tree = ttk.Treeview(self.root, columns=cols, show="headings", selectmode="browse")
        self.tree.heading("server", text="SERVERS")
        self.tree.heading("players", text="PLAYERS")
        self.tree.heading("mode", text="GAME MODE")
        self.tree.heading("map", text="MAP")
        self.tree.heading("bot", text="BOT")
        self.tree.heading("ping", text="EST. PING")
        self.tree.heading("region", text="HOST REGION")

        self.tree.column("server", width=220)
        self.tree.column("players", width=80, anchor=tk.CENTER)
        self.tree.column("mode", width=155)
        self.tree.column("map", width=145)
        self.tree.column("bot", width=65, anchor=tk.CENTER)
        self.tree.column("ping", width=95, anchor=tk.CENTER)
        self.tree.column("region", width=230)

        self.tree.tag_configure("green", foreground="#22e038")
        self.tree.tag_configure("yellow", foreground="#f5b82e")
        self.tree.tag_configure("red", foreground="#ff4d4d")
        self.tree.tag_configure("unknown", foreground="#999999")

        self.tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 6))
        self.tree.bind("<Double-1>", self._on_double_click)
        self.tree.bind("<Button-3>", self._on_right_click)

        footer = tk.Label(
            self.root,
            text="Matches Bodycam's active server list + real host region & ping. Double-click to join via Steam.",
            bg="#141414",
            fg="#888888",
            font=("Consolas", 9),
            pady=4,
        )
        footer.pack(fill=tk.X)

    def refresh(self):
        self.status_lbl.config(text="Querying Active Servers...")
        self.root.update_idletasks()
        try:
            self.all_lobbies = self.steam.fetch_lobbies(
                only_active_matches=self.only_active_var.get(),
                max_results=250,
            )
            self._render_table()
        except Exception as exc:
            self.status_lbl.config(text=f"Error: {exc}")

    def _pick_meta(self, meta: dict, *candidates: str, default: str = "-") -> str:
        lower_map = {k.lower(): v for k, v in meta.items()}
        for cand in candidates:
            val = lower_map.get(cand.lower())
            if val not in (None, ""):
                return val
        return default

    def _render_table(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        query = self.search_var.get().strip().lower()
        shown = 0
        enriched = []

        for lobby in self.all_lobbies:
            meta = lobby["meta"]
            lower_meta = {k.lower(): v for k, v in meta.items()}

            # Exclude our own lobby / session
            owning_id = str(lower_meta.get("owningid", ""))
            if self.steam.my_steam_id and (
                lobby["owner_id"] == self.steam.my_steam_id or owning_id == str(self.steam.my_steam_id)
            ):
                continue

            # Extra safety filter if InGame_s wasn't filtered server-side
            if self.only_active_var.get() and lower_meta.get("ingame_s") != "1":
                continue

            members = lobby["members"]
            limit = lobby["limit"]
            if self.hide_full_var.get() and limit > 0 and members >= limit:
                continue

            name = lower_meta.get("owningname_s") or lower_meta.get("owningname") or lobby["owner_name"] or f"Lobby {lobby['lobby_id']}"
            mode = self._pick_meta(meta, "GameMode_s", "GameMode", "GAMEMODE", default="-")

            want_versus = self.only_versus_var.get()
            want_wingman = self.only_wingman_var.get()
            if want_versus or want_wingman:
                m_low = mode.lower()
                match_mode = (want_versus and "versus" in m_low) or (want_wingman and "wingman" in m_low)
                if not match_mode:
                    continue
            map_name = self._pick_meta(meta, "Map_s", "MapName_s", "MapName", "Map", "MAPNAME", default="-")

            raw_bot = self._pick_meta(meta, "Bots_s", "Bot_s", "Bot", "Bots", default="-").lower()
            if raw_bot in ("true", "1", "on", "yes"):
                bot = "On"
            elif raw_bot in ("false", "0", "off", "no"):
                bot = "Off"
            else:
                bot = "-"

            region_label, est_ping, tag = parse_p2pping(lower_meta.get("p2pping", ""), self.origin_var.get())
            if self.only_close_var.get() and tag not in ("green", "yellow"):
                continue

            if query and not (
                query in name.lower() or query in mode.lower() or query in map_name.lower() or query in region_label.lower()
            ):
                continue

            ping_str = f"~{est_ping} ms" if est_ping is not None else "?"
            players_str = f"{members}/{limit}" if limit > 0 else str(members)
            sort_ping = est_ping if est_ping is not None else 9999

            enriched.append((sort_ping, name, players_str, mode, map_name, bot, ping_str, region_label, tag, str(lobby["lobby_id"])))

        enriched.sort(key=lambda r: (r[0], r[1].lower()))

        for row in enriched:
            _, name, players_str, mode, map_name, bot, ping_str, region_label, tag, lid = row
            self.tree.insert("", tk.END, iid=lid, values=(name, players_str, mode, map_name, bot, ping_str, region_label), tags=(tag,))
            shown += 1

        self.status_lbl.config(text=f"SERVERS ({shown})")

    def _on_double_click(self, _event):
        sel = self.tree.selection()
        if not sel:
            return
        lobby_id = sel[0]
        join_url = f"steam://joinlobby/{APP_ID}/{lobby_id}"
        self.status_lbl.config(text=f"Launching {join_url} ...")
        webbrowser.open(join_url)

    def _on_right_click(self, event):
        row_id = self.tree.identify_row(event.y)
        if not row_id:
            return
        for lobby in self.all_lobbies:
            if str(lobby["lobby_id"]) == row_id:
                dump = "\n".join(f"{k} = {v}" for k, v in sorted(lobby["meta"].items())) or "(No metadata keys)"
                messagebox.showinfo(f"Raw Lobby Metadata ({row_id})", dump)
                break


def main():
    try:
        steam = SteamMatchmakingClient(DLL_PATH)
    except Exception as exc:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("Steamworks Initialization Error", str(exc))
        sys.exit(1)

    root = tk.Tk()
    app = LobbyBrowserApp(root, steam)

    def on_close():
        steam.shutdown()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_close)
    root.mainloop()


if __name__ == "__main__":
    main()



