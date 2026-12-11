import ctypes
import json
import os
import re
import sys
import threading
import time
import webbrowser
import tkinter as tk
from tkinter import ttk, messagebox

APP_ID = 2406770
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
APPID_PATH = os.path.join(BASE_DIR, "steam_appid.txt")
DLL_PATH = os.path.join(BASE_DIR, "steam_api64.dll")
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")

if not os.path.exists(APPID_PATH):
    with open(APPID_PATH, "w", encoding="utf-8") as f:
        f.write(str(APP_ID))

os.chdir(BASE_DIR)
os.environ["SteamAppId"] = str(APP_ID)
os.environ["SteamGameId"] = str(APP_ID)

POP_NAMES = {
    "hkg": "Hong Kong (Asia)", "sgp": "Singapore (Asia)", "twp": "Taipei (Asia)",
    "seo": "Seoul (Asia)", "tyo": "Tokyo (Asia)", "osa": "Osaka (Asia)",
    "maa": "Chennai (India)", "bom": "Mumbai (India)", "dxb": "Dubai (Middle East)",
    "syd": "Sydney (Oceania)", "gum": "Guam (Oceania)", "lax": "Los Angeles (US West)",
    "sea": "Seattle (US West)", "sjc": "San Jose (US West)", "ord": "Chicago (US Central)",
    "dfw": "Dallas (US Central)", "iad": "Virginia (US East)", "atl": "Atlanta (US East)",
    "gru": "Sao Paulo (South America)", "lhr": "London (Europe)", "fra": "Frankfurt (Europe)",
    "ams": "Amsterdam (Europe)", "par": "Paris (Europe)", "mad": "Madrid (Europe)",
    "vie": "Vienna (Europe)", "waw": "Warsaw (Europe)", "sto": "Stockholm (Europe)",
    "hel": "Helsinki (Europe)", "jnb": "Johannesburg (Africa)",
}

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
    "PH": "Philippines (PH)", "SG": "Singapore (SG)", "MY": "Singapore (SG)",
    "ID": "Singapore (SG)", "TH": "Singapore (SG)", "VN": "Singapore (SG)",
    "JP": "Japan (JP)", "KR": "South Korea (KR)", "AU": "Australia (AU)",
    "NZ": "Australia (AU)", "US": "US West (US-W)", "CA": "Canada (CA)",
    "GB": "Europe / UK (EU)", "DE": "Europe / UK (EU)", "FR": "Europe / UK (EU)",
    "NL": "Europe / UK (EU)", "BR": "Brazil (BR)",
}

COMPETITIVE_KEYWORDS = ("versus", "wingman", "ranked", "competitive")


def is_competitive_mode(mode_str: str) -> bool:
    m = mode_str.strip().lower()
    return any(kw in m for kw in COMPETITIVE_KEYWORDS)


def parse_p2pping(p2pping: str, origin_name: str = "Philippines (PH)") -> tuple[str, int | None, str]:
    if not p2pping:
        return ("Unknown", None, "unknown")

    entries = []
    for part in p2pping.split(","):
        m = re.match(r"^([a-zA-Z]+)\d*=(\d+)", part.strip())
        if m:
            entries.append((int(m.group(2)), m.group(1).lower()))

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

    tag = "green" if best_est <= 100 else ("yellow" if best_est <= 165 else "red")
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
        self.lock = threading.Lock()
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
        err_buf = ctypes.create_string_buffer(1024)
        if hasattr(L, "SteamAPI_InitFlat"):
            L.SteamAPI_InitFlat.argtypes = [ctypes.c_char_p]
            L.SteamAPI_InitFlat.restype = ctypes.c_int
            res = L.SteamAPI_InitFlat(err_buf)
        elif hasattr(L, "SteamInternal_SteamAPI_Init"):
            L.SteamInternal_SteamAPI_Init.argtypes = [ctypes.c_char_p, ctypes.c_void_p]
            L.SteamInternal_SteamAPI_Init.restype = ctypes.c_int
            res = L.SteamInternal_SteamAPI_Init(err_buf, None)
        else:
            raise RuntimeError("No supported SteamAPI init export found in steam_api64.dll.")
        if res != 0:
            raise RuntimeError(err_buf.value.decode("utf-8", errors="ignore") or f"Steam init error {res}")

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
            ctypes.c_void_p, ctypes.c_uint64, ctypes.POINTER(ctypes.c_bool),
        ]
        L.SteamAPI_ISteamUtils_IsAPICallCompleted.restype = ctypes.c_bool

        L.SteamAPI_ISteamFriends_GetFriendPersonaName.argtypes = [ctypes.c_void_p, ctypes.c_uint64]
        L.SteamAPI_ISteamFriends_GetFriendPersonaName.restype = ctypes.c_char_p
        L.SteamAPI_ISteamFriends_RequestUserInformation.argtypes = [ctypes.c_void_p, ctypes.c_uint64, ctypes.c_bool]
        L.SteamAPI_ISteamFriends_RequestUserInformation.restype = ctypes.c_bool

        L.SteamAPI_ISteamMatchmaking_AddRequestLobbyListStringFilter.argtypes = [
            ctypes.c_void_p, ctypes.c_char_p, ctypes.c_char_p, ctypes.c_int,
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
            ctypes.c_void_p, ctypes.c_uint64, ctypes.c_int,
            ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_int,
        ]
        L.SteamAPI_ISteamMatchmaking_GetLobbyDataByIndex.restype = ctypes.c_bool

    def get_my_country(self) -> str:
        with self.lock:
            if self.utils:
                raw = self.lib.SteamAPI_ISteamUtils_GetIPCountry(self.utils)
                if raw:
                    cc = raw.decode("utf-8", errors="ignore").strip().upper()
                    if len(cc) == 2:
                        return cc
        return "PH"

    def fetch_lobbies(self, only_active_matches: bool = True, max_results: int = 250, timeout_sec: float = 6.0) -> list[dict]:
        with self.lock:
            if only_active_matches:
                self.lib.SteamAPI_ISteamMatchmaking_AddRequestLobbyListStringFilter(self.mm, b"InGame_s", b"1", 0)
                self.lib.SteamAPI_ISteamMatchmaking_AddRequestLobbyListStringFilter(self.mm, b"LOCKED_LOBBY_b", b"false", 0)
            self.lib.SteamAPI_ISteamMatchmaking_AddRequestLobbyListResultCountFilter(self.mm, max_results)
            self.lib.SteamAPI_ISteamMatchmaking_AddRequestLobbyListDistanceFilter(self.mm, 3)
            call_handle = self.lib.SteamAPI_ISteamMatchmaking_RequestLobbyList(self.mm)

        if not call_handle:
            return []

        failed = ctypes.c_bool(False)
        deadline = time.time() + timeout_sec
        while time.time() < deadline:
            with self.lock:
                self.lib.SteamAPI_RunCallbacks()
                done = self.utils and self.lib.SteamAPI_ISteamUtils_IsAPICallCompleted(
                    self.utils, call_handle, ctypes.byref(failed)
                )
            if done:
                break
            time.sleep(0.04)

        lobby_ids = []
        with self.lock:
            for idx in range(max_results):
                lobby_id = self.lib.SteamAPI_ISteamMatchmaking_GetLobbyByIndex(self.mm, idx)
                if not lobby_id:
                    break
                lobby_ids.append(lobby_id)
                self.lib.SteamAPI_ISteamMatchmaking_RequestLobbyData(self.mm, lobby_id)
                owner_id = self.lib.SteamAPI_ISteamMatchmaking_GetLobbyOwner(self.mm, lobby_id)
                if owner_id and self.friends:
                    self.lib.SteamAPI_ISteamFriends_RequestUserInformation(self.friends, owner_id, True)

        for _ in range(12):
            with self.lock:
                self.lib.SteamAPI_RunCallbacks()
            time.sleep(0.03)

        lobbies = []
        with self.lock:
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
                data[key_buf.value.decode("utf-8", errors="ignore")] = val_buf.value.decode("utf-8", errors="ignore")
        return data

    def shutdown(self):
        with self.lock:
            self.lib.SteamAPI_Shutdown()


class LobbyBrowserApp:
    def __init__(self, root: tk.Tk, steam: SteamMatchmakingClient):
        self.root = root
        self.steam = steam
        self.my_country = self.steam.get_my_country()
        self.all_lobbies: list[dict] = []
        self._is_fetching = False
        self.prefs = self._load_prefs()

        self.root.title("Bodycam Server Browser")
        self.root.geometry("1160x620")
        self.root.configure(bg="#141414")

        self._build_ui()
        self.refresh()

    def _load_prefs(self) -> dict:
        default_profile = COUNTRY_TO_PROFILE.get(self.my_country, "Philippines (PH)")
        defaults = {
            "only_active": True,
            "only_low_ping": False,
            "competitive": False,
            "casual": False,
            "ping_origin": default_profile,
        }
        try:
            if os.path.exists(CONFIG_PATH):
                with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                if isinstance(saved, dict):
                    defaults.update(saved)
        except Exception:
            pass
        if defaults.get("ping_origin") not in ORIGIN_PROFILES:
            defaults["ping_origin"] = default_profile
        return defaults

    def _save_prefs(self):
        data = {
            "only_active": bool(self.only_active_var.get()),
            "only_low_ping": bool(self.only_close_var.get()),
            "competitive": bool(self.comp_var.get()),
            "casual": bool(self.casual_var.get()),
            "ping_origin": str(self.origin_var.get()),
        }
        try:
            with open(CONFIG_PATH, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except Exception:
            pass

    def _on_filter_change(self):
        self._save_prefs()
        self._render_table()

    def _on_active_toggle(self):
        self._save_prefs()
        self.refresh()

    def _build_ui(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview", background="#1e1e1e", foreground="#e6e6e6", fieldbackground="#1e1e1e", rowheight=26, font=("Consolas", 10))
        style.configure("Treeview.Heading", background="#2b1717", foreground="#ff6b6b", font=("Consolas", 10, "bold"))

        top = tk.Frame(self.root, bg="#141414", pady=8, padx=10)
        top.pack(fill=tk.X)

        self.refresh_btn = tk.Button(
            top, text="↻ Refresh", command=self.refresh,
            bg="#8b2626", fg="white", font=("Consolas", 10, "bold"), relief=tk.FLAT, padx=10, pady=4,
        )
        self.refresh_btn.pack(side=tk.LEFT)

        self.only_active_var = tk.BooleanVar(value=self.prefs["only_active"])
        tk.Checkbutton(
            top, text="Active Matches", variable=self.only_active_var, command=self._on_active_toggle,
            bg="#141414", fg="#e6e6e6", selectcolor="#2b2b2b", activebackground="#141414", activeforeground="white", font=("Consolas", 10),
        ).pack(side=tk.LEFT, padx=8)

        self.only_close_var = tk.BooleanVar(value=self.prefs["only_low_ping"])
        tk.Checkbutton(
            top, text="Low-Ping (< 100ms)", variable=self.only_close_var, command=self._on_filter_change,
            bg="#141414", fg="#e6e6e6", selectcolor="#2b2b2b", activebackground="#141414", activeforeground="white", font=("Consolas", 10),
        ).pack(side=tk.LEFT, padx=6)

        self.comp_var = tk.BooleanVar(value=self.prefs["competitive"])
        tk.Checkbutton(
            top, text="Competitive", variable=self.comp_var, command=self._on_filter_change,
            bg="#141414", fg="#ff8566", selectcolor="#2b2b2b", activebackground="#141414", activeforeground="white", font=("Consolas", 10, "bold"),
        ).pack(side=tk.LEFT, padx=6)

        self.casual_var = tk.BooleanVar(value=self.prefs["casual"])
        tk.Checkbutton(
            top, text="Casual", variable=self.casual_var, command=self._on_filter_change,
            bg="#141414", fg="#66d9ff", selectcolor="#2b2b2b", activebackground="#141414", activeforeground="white", font=("Consolas", 10, "bold"),
        ).pack(side=tk.LEFT, padx=6)

        tk.Label(top, text="Ping From:", bg="#141414", fg="#aaaaaa", font=("Consolas", 10)).pack(side=tk.LEFT, padx=(8, 4))
        self.origin_var = tk.StringVar(value=self.prefs["ping_origin"])
        origin_box = ttk.Combobox(top, textvariable=self.origin_var, values=list(ORIGIN_PROFILES.keys()), state="readonly", width=17, font=("Consolas", 9))
        origin_box.pack(side=tk.LEFT, padx=(0, 6))
        origin_box.bind("<<ComboboxSelected>>", lambda *_: self._on_filter_change())

        tk.Label(top, text="Search:", bg="#141414", fg="#aaaaaa", font=("Consolas", 10)).pack(side=tk.LEFT, padx=(6, 4))
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._render_table())
        tk.Entry(top, textvariable=self.search_var, bg="#262626", fg="white", insertbackground="white", relief=tk.FLAT, width=14, font=("Consolas", 10)).pack(side=tk.LEFT)

        self.status_lbl = tk.Label(top, text="Ready", bg="#141414", fg="#aaaaaa", font=("Consolas", 10))
        self.status_lbl.pack(side=tk.RIGHT)

        cols = ("server", "slots", "players", "mode", "map", "bot", "ping", "region")
        self.tree = ttk.Treeview(self.root, columns=cols, show="headings", selectmode="browse")
        self.tree.heading("server", text="SERVERS")
        self.tree.heading("slots", text="MAX SLOTS")
        self.tree.heading("players", text="PLAYERS")
        self.tree.heading("mode", text="GAME MODE")
        self.tree.heading("map", text="MAP")
        self.tree.heading("bot", text="BOT")
        self.tree.heading("ping", text="EST. PING")
        self.tree.heading("region", text="HOST REGION")

        self.tree.column("server", width=215)
        self.tree.column("slots", width=80, anchor=tk.CENTER)
        self.tree.column("players", width=75, anchor=tk.CENTER)
        self.tree.column("mode", width=150)
        self.tree.column("map", width=140)
        self.tree.column("bot", width=60, anchor=tk.CENTER)
        self.tree.column("ping", width=90, anchor=tk.CENTER)
        self.tree.column("region", width=225)

        self.tree.tag_configure("green", foreground="#22e038")
        self.tree.tag_configure("yellow", foreground="#f5b82e")
        self.tree.tag_configure("red", foreground="#ff4d4d")
        self.tree.tag_configure("unknown", foreground="#999999")

        self.tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 6))
        self.tree.bind("<Double-1>", self._on_double_click)
        self.tree.bind("<Button-3>", self._on_right_click)

        footer = tk.Label(
            self.root,
            text="Double-click a server to join via Steam. Competitive = Versus / Wingman | Casual = Deathmatch, GunGame, HardPoint, Zombie, etc.",
            bg="#141414", fg="#888888", font=("Consolas", 9), pady=4,
        )
        footer.pack(fill=tk.X)

    def refresh(self):
        if self._is_fetching:
            return
        self._is_fetching = True
        self.refresh_btn.config(state=tk.DISABLED)
        self.status_lbl.config(text="Querying Active Servers...")
        only_active = self.only_active_var.get()

        def worker():
            try:
                lobbies = self.steam.fetch_lobbies(only_active_matches=only_active, max_results=250)
                self.root.after(0, lambda: self._on_fetch_done(lobbies, None))
            except Exception as exc:
                self.root.after(0, lambda: self._on_fetch_done([], str(exc)))

        threading.Thread(target=worker, daemon=True).start()

    def _on_fetch_done(self, lobbies: list[dict], err: str | None):
        self._is_fetching = False
        self.refresh_btn.config(state=tk.NORMAL)
        if err:
            self.status_lbl.config(text=f"Error: {err}")
            return
        self.all_lobbies = lobbies
        self._render_table()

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
        want_comp = self.comp_var.get()
        want_casual = self.casual_var.get()
        shown = 0
        enriched = []

        for lobby in self.all_lobbies:
            meta = lobby["meta"]
            lower_meta = {k.lower(): v for k, v in meta.items()}

            owning_id = str(lower_meta.get("owningid", ""))
            if self.steam.my_steam_id and (
                lobby["owner_id"] == self.steam.my_steam_id or owning_id == str(self.steam.my_steam_id)
            ):
                continue

            if self.only_active_var.get() and lower_meta.get("ingame_s") != "1":
                continue

            name = lower_meta.get("owningname_s") or lower_meta.get("owningname") or lobby["owner_name"] or f"Lobby {lobby['lobby_id']}"
            mode = self._pick_meta(meta, "GameMode_s", "GameMode", "GAMEMODE", default="-")

            if want_comp or want_casual:
                comp = is_competitive_mode(mode)
                if not ((want_comp and comp) or (want_casual and not comp)):
                    continue

            try:
                pub_max = int(lower_meta.get("numpubconn", 0))
            except ValueError:
                pub_max = 0
            limit = lobby["limit"] if lobby["limit"] > 0 else pub_max
            slots_str = str(limit) if limit > 0 else "-"

            live_members = lobby.get("members", 0)
            custom_players = None
            for k in ("players_i", "playercount_i", "currentplayers_i", "players_s", "playercount_s"):
                if k in lower_meta and str(lower_meta[k]).isdigit():
                    custom_players = int(lower_meta[k])
                    break

            if custom_players is not None and custom_players > 0:
                players_str = str(custom_players)
            elif live_members > 0:
                players_str = str(live_members)
            else:
                players_str = "N/A"

            map_name = self._pick_meta(meta, "Map_s", "MapName_s", "MapName", "Map", "MAPNAME", default="-")
            raw_bot = self._pick_meta(meta, "Bots_s", "Bot_s", "Bot", "Bots", default="-").lower()
            bot = "On" if raw_bot in ("true", "1", "on", "yes") else ("Off" if raw_bot in ("false", "0", "off", "no") else "-")

            region_label, est_ping, tag = parse_p2pping(lower_meta.get("p2pping", ""), self.origin_var.get())
            if self.only_close_var.get() and (est_ping is None or est_ping > 100):
                continue

            if query and not (
                query in name.lower() or query in mode.lower() or query in map_name.lower() or query in region_label.lower()
            ):
                continue

            ping_str = f"~{est_ping} ms" if est_ping is not None else "?"
            sort_ping = est_ping if est_ping is not None else 9999
            enriched.append((sort_ping, name, slots_str, players_str, mode, map_name, bot, ping_str, region_label, tag, str(lobby["lobby_id"])))

        enriched.sort(key=lambda r: (r[0], r[1].lower()))

        for row in enriched:
            _, name, slots_str, players_str, mode, map_name, bot, ping_str, region_label, tag, lid = row
            self.tree.insert("", tk.END, iid=lid, values=(name, slots_str, players_str, mode, map_name, bot, ping_str, region_label), tags=(tag,))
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

