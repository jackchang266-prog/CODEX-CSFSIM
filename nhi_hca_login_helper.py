#!/usr/bin/env python3
"""Launch CSFSIM and guide safe HCA medical staff card authentication.

This helper intentionally does not accept, store, read, or type PIN values.
The medical staff member must enter the PIN in the official CSFSIM window.
"""

from __future__ import annotations

import argparse
import configparser
import ctypes
from ctypes import wintypes
from dataclasses import dataclass
from pathlib import Path
import subprocess
import sys
import time


DEFAULT_NHI_BIN = Path(r"C:\NHI\BIN")
DEFAULT_CSFSIM = DEFAULT_NHI_BIN / "csfsim.exe"
DEFAULT_READER_CONFIG = Path(r"C:\NHI\INI\ReaderCFG0.ini")
REQUIRED_DLLS = [
    "HCAAPI.dll",
    "HCACSAPI.dll",
    "HCACSPKCS11.dll",
    "HCAPKCS11.dll",
    "HCAUtility.dll",
]
CSFSIM_WINDOW_KEYWORDS = ["讀卡機控制軟體主控台", "CSFSIM", "csfsim"]

SCARD_SCOPE_USER = 0
SCARD_S_SUCCESS = 0
SCARD_E_TIMEOUT = 0x8010000A
SCARD_E_NO_READERS_AVAILABLE = 0x8010002E
SCARD_STATE_UNAWARE = 0x0000
SCARD_STATE_CHANGED = 0x0002
SCARD_STATE_UNKNOWN = 0x0004
SCARD_STATE_UNAVAILABLE = 0x0008
SCARD_STATE_EMPTY = 0x0010
SCARD_STATE_PRESENT = 0x0020


@dataclass(frozen=True)
class ReaderSnapshot:
    name: str
    present: bool
    state_label: str
    atr_hex: str


@dataclass(frozen=True)
class ReaderConfig:
    medical_reader: str | None
    health_card_reader: str | None
    source: Path | None


def hresult(value: int) -> int:
    """Return a Windows LONG as unsigned HRESULT-style hex value."""
    return ctypes.c_ulong(value).value


def format_scard_error(value: int) -> str:
    code = hresult(value)
    known = {
        SCARD_E_TIMEOUT: "SCARD_E_TIMEOUT",
        SCARD_E_NO_READERS_AVAILABLE: "SCARD_E_NO_READERS_AVAILABLE",
    }.get(code)
    if known:
        return f"{known} (0x{code:08X})"
    return f"0x{code:08X}"


class SCardError(RuntimeError):
    def __init__(self, message: str, code: int):
        super().__init__(f"{message}: {format_scard_error(code)}")
        self.code = code


class SCARD_READERSTATEW(ctypes.Structure):
    _fields_ = [
        ("szReader", wintypes.LPCWSTR),
        ("pvUserData", wintypes.LPVOID),
        ("dwCurrentState", wintypes.DWORD),
        ("dwEventState", wintypes.DWORD),
        ("cbAtr", wintypes.DWORD),
        ("rgbAtr", ctypes.c_ubyte * 36),
    ]


class SmartCardContext:
    def __init__(self) -> None:
        self.winscard = ctypes.WinDLL("winscard.dll")
        self.context = wintypes.LPVOID()
        self._configure()

    def _configure(self) -> None:
        self.winscard.SCardEstablishContext.argtypes = [
            wintypes.DWORD,
            wintypes.LPCVOID,
            wintypes.LPCVOID,
            ctypes.POINTER(wintypes.LPVOID),
        ]
        self.winscard.SCardEstablishContext.restype = wintypes.LONG

        self.winscard.SCardReleaseContext.argtypes = [wintypes.LPVOID]
        self.winscard.SCardReleaseContext.restype = wintypes.LONG

        self.winscard.SCardListReadersW.argtypes = [
            wintypes.LPVOID,
            wintypes.LPCWSTR,
            wintypes.LPWSTR,
            ctypes.POINTER(wintypes.DWORD),
        ]
        self.winscard.SCardListReadersW.restype = wintypes.LONG

        self.winscard.SCardGetStatusChangeW.argtypes = [
            wintypes.LPVOID,
            wintypes.DWORD,
            ctypes.POINTER(SCARD_READERSTATEW),
            wintypes.DWORD,
        ]
        self.winscard.SCardGetStatusChangeW.restype = wintypes.LONG

    def __enter__(self) -> "SmartCardContext":
        result = self.winscard.SCardEstablishContext(
            SCARD_SCOPE_USER, None, None, ctypes.byref(self.context)
        )
        if result != SCARD_S_SUCCESS:
            raise SCardError("無法建立 Smart Card context", result)
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if self.context:
            self.winscard.SCardReleaseContext(self.context)

    def list_readers(self) -> list[str]:
        length = wintypes.DWORD(0)
        result = self.winscard.SCardListReadersW(
            self.context, None, None, ctypes.byref(length)
        )
        if hresult(result) == SCARD_E_NO_READERS_AVAILABLE:
            return []
        if result != SCARD_S_SUCCESS:
            raise SCardError("無法列出 Smart Card readers", result)

        buffer = ctypes.create_unicode_buffer(length.value)
        result = self.winscard.SCardListReadersW(
            self.context, None, buffer, ctypes.byref(length)
        )
        if result != SCARD_S_SUCCESS:
            raise SCardError("無法讀取 Smart Card readers", result)
        return [item for item in buffer.value.split("\x00") if item]

    def snapshot_readers(self, readers: list[str]) -> list[ReaderSnapshot]:
        if not readers:
            return []

        states = (SCARD_READERSTATEW * len(readers))()
        for index, reader in enumerate(readers):
            states[index].szReader = reader
            states[index].dwCurrentState = SCARD_STATE_UNAWARE

        result = self.winscard.SCardGetStatusChangeW(
            self.context, 0, states, len(readers)
        )
        if result != SCARD_S_SUCCESS:
            raise SCardError("偵測讀卡機狀態失敗", result)

        return [reader_snapshot(readers[index], states[index]) for index in range(len(readers))]

    def wait_for_card(self, readers: list[str], timeout_seconds: int) -> tuple[str | None, str]:
        if not readers:
            return None, "找不到 Smart Card reader，請確認讀卡機驅動與連線。"

        states = (SCARD_READERSTATEW * len(readers))()
        for index, reader in enumerate(readers):
            states[index].szReader = reader
            states[index].dwCurrentState = SCARD_STATE_UNAWARE

        deadline = time.monotonic() + timeout_seconds
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return None, f"等待 {timeout_seconds} 秒仍未偵測到卡片。"

            wait_ms = min(int(remaining * 1000), 1000)
            result = self.winscard.SCardGetStatusChangeW(
                self.context, wait_ms, states, len(readers)
            )
            if hresult(result) == SCARD_E_TIMEOUT:
                continue
            if result != SCARD_S_SUCCESS:
                raise SCardError("偵測讀卡機狀態失敗", result)

            for index, state in enumerate(states):
                if state.dwEventState & SCARD_STATE_PRESENT:
                    return readers[index], "已偵測到卡片。"
                if state.dwEventState & SCARD_STATE_UNKNOWN:
                    print(f"[WARN] Reader 狀態未知: {readers[index]}")
                elif state.dwEventState & SCARD_STATE_UNAVAILABLE:
                    print(f"[WARN] Reader 無法使用: {readers[index]}")
                elif state.dwEventState & SCARD_STATE_EMPTY:
                    pass

                if state.dwEventState & SCARD_STATE_CHANGED:
                    state.dwCurrentState = state.dwEventState


def reader_snapshot(reader: str, state: SCARD_READERSTATEW) -> ReaderSnapshot:
    present = bool(state.dwEventState & SCARD_STATE_PRESENT)
    if state.dwEventState & SCARD_STATE_UNKNOWN:
        label = "狀態未知"
    elif state.dwEventState & SCARD_STATE_UNAVAILABLE:
        label = "無法使用"
    elif present:
        label = "有卡片"
    elif state.dwEventState & SCARD_STATE_EMPTY:
        label = "空的"
    else:
        label = "未變更/未知"

    atr = bytes(state.rgbAtr[: state.cbAtr])
    atr_hex = atr.hex(" ").upper() if present and atr else ""
    return ReaderSnapshot(reader, present, label, atr_hex)


def read_reader_config(path: Path) -> ReaderConfig:
    if not path.exists():
        return ReaderConfig(None, None, None)

    parser = configparser.ConfigParser()
    parser.read(path, encoding="cp950")
    medical_reader = None
    health_card_reader = None
    if parser.has_section("ReaderCFG"):
        medical_reader = parser.get("ReaderCFG", "HPC_ReaderName", fallback=None)
        health_card_reader = parser.get("ReaderCFG", "HC_ReaderName", fallback=None)
    return ReaderConfig(medical_reader, health_card_reader, path)


def role_for_reader(name: str, reader_config: ReaderConfig) -> str:
    if reader_config.medical_reader and name == reader_config.medical_reader:
        return "醫事/醫師卡 reader"
    if reader_config.health_card_reader and name == reader_config.health_card_reader:
        return "健保卡 reader"
    return "未設定角色"


def print_reader_config(reader_config: ReaderConfig) -> None:
    if not reader_config.source:
        print(f"[WARN] 找不到 reader 設定檔: {DEFAULT_READER_CONFIG}")
        return
    print(f"[OK] 已讀取 reader 設定檔: {reader_config.source}")
    print(f"  醫事/醫師卡 reader: {reader_config.medical_reader or '(未設定)'}")
    print(f"  健保卡 reader: {reader_config.health_card_reader or '(未設定)'}")


def print_reader_snapshots(
    snapshots: list[ReaderSnapshot], reader_config: ReaderConfig | None = None
) -> None:
    if not snapshots:
        print("[ERROR] 找不到 Smart Card reader，請確認讀卡機連線與驅動。")
        return

    print("[INFO] Smart Card reader 位置:")
    for index, snapshot in enumerate(snapshots, start=1):
        role = role_for_reader(snapshot.name, reader_config) if reader_config else "未設定角色"
        print(f"  {index}. {snapshot.name} - {snapshot.state_label} - {role}")
        if snapshot.atr_hex:
            print(f"     ATR: {snapshot.atr_hex}")

    if reader_config:
        visible_names = {snapshot.name for snapshot in snapshots}
        expected = [
            ("醫事/醫師卡 reader", reader_config.medical_reader),
            ("健保卡 reader", reader_config.health_card_reader),
        ]
        for role, name in expected:
            if name and name not in visible_names:
                print(f"[WARN] CSFSIM 設定的 {role} 目前未被 Windows PC/SC 偵測到: {name}")


def select_medical_reader(
    snapshots: list[ReaderSnapshot],
    medical_reader_hint: str | None,
    reader_config: ReaderConfig,
) -> tuple[str | None, str]:
    present = [snapshot for snapshot in snapshots if snapshot.present]
    configured_medical = reader_config.medical_reader
    if medical_reader_hint:
        hint = medical_reader_hint.casefold()
        matches = [
            snapshot
            for snapshot in present
            if hint in snapshot.name.casefold()
        ]
        if len(matches) == 1:
            return matches[0].name, "已依 --medical-reader 指定醫事卡 reader。"
        if len(matches) > 1:
            return None, f"--medical-reader '{medical_reader_hint}' 同時符合多個有卡片的 reader，請給更精確的名稱片段。"
        return None, f"--medical-reader '{medical_reader_hint}' 沒有符合任何目前插卡的 reader。"

    if configured_medical:
        matches = [snapshot for snapshot in snapshots if snapshot.name == configured_medical]
        if not matches:
            if len(present) == 1:
                return (
                    present[0].name,
                    f"設定檔指定的醫事/醫師卡 reader 不在目前清單中，已改用唯一有卡片的 reader: {present[0].name}",
                )
            if len(present) > 1:
                return None, f"設定檔指定的醫事/醫師卡 reader 不在目前 reader 清單中，且有多個 reader 插卡，請用 --medical-reader 指定: {configured_medical}"
            return None, f"設定檔指定的醫事/醫師卡 reader 不在目前 reader 清單中: {configured_medical}"
        if matches[0].present:
            return configured_medical, "已依 ReaderCFG0.ini 的 HPC_ReaderName 指定醫事/醫師卡 reader。"

        fallback_present = [snapshot for snapshot in present if snapshot.name != configured_medical]
        if len(fallback_present) == 1:
            return (
                fallback_present[0].name,
                f"設定的醫事/醫師卡 reader 沒有卡片，已自動改找另一個有卡 reader: {fallback_present[0].name}",
            )
        if len(fallback_present) > 1:
            return None, f"醫事/醫師卡 reader 尚未偵測到卡片，且其他多個 reader 插卡，請用 --medical-reader 指定: {configured_medical}"
        return None, f"醫事/醫師卡 reader 尚未偵測到卡片: {configured_medical}"

    if len(present) == 1:
        return present[0].name, "只有一個 reader 有卡片，暫定為醫事卡位置。"
    if len(present) > 1:
        return None, "偵測到多個 reader 都有卡片；為避免誤認健保卡/醫事卡，請用 --medical-reader 指定醫事卡 reader 名稱片段。"
    return None, "目前沒有 reader 偵測到卡片。"


def reject_pin_arguments(argv: list[str]) -> None:
    for arg in argv:
        lowered = arg.lower()
        if lowered == "--pin" or lowered.startswith("--pin=") or lowered == "/pin":
            print(
                "[ERROR] 不支援自動填入 PIN。請由醫事人員本人在 CSFSIM 官方畫面輸入 PIN。",
                file=sys.stderr,
            )
            raise SystemExit(2)


def parse_args(argv: list[str]) -> argparse.Namespace:
    reject_pin_arguments(argv)
    parser = argparse.ArgumentParser(
        description=(
            "啟動 CSFSIM、偵測 Smart Card reader/卡片，並提示使用者在官方畫面手動輸入 PIN。"
        )
    )
    parser.add_argument(
        "--csfsim-path",
        type=Path,
        default=DEFAULT_CSFSIM,
        help=rf"CSFSIM.EXE 路徑，預設 {DEFAULT_CSFSIM}",
    )
    parser.add_argument(
        "--nhi-bin",
        type=Path,
        default=DEFAULT_NHI_BIN,
        help=rf"NHI BIN 目錄，預設 {DEFAULT_NHI_BIN}",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=60,
        help="等待卡片/視窗秒數，預設 60。",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="只檢查檔案與讀卡機，不啟動 CSFSIM。",
    )
    parser.add_argument(
        "--list-readers",
        action="store_true",
        help="列出所有 Smart Card reader 與卡片狀態，然後結束。",
    )
    parser.add_argument(
        "--medical-reader",
        help="指定醫事人員卡所在 reader 的名稱片段；兩張卡同時插入時建議使用。",
    )
    parser.add_argument(
        "--reader-config",
        type=Path,
        default=DEFAULT_READER_CONFIG,
        help=rf"CSFSIM reader 設定檔，預設 {DEFAULT_READER_CONFIG}",
    )
    parser.add_argument(
        "--open-csfsim-anyway",
        action="store_true",
        help="即使醫事/醫師卡 reader 未被 Windows 偵測到，也仍然開啟 CSFSIM 供人工檢查。",
    )
    args = parser.parse_args(argv)
    if args.timeout < 1:
        parser.error("--timeout 必須大於 0")
    return args


def check_required_files(nhi_bin: Path, csfsim_path: Path) -> list[Path]:
    required = [csfsim_path] + [nhi_bin / name for name in REQUIRED_DLLS]
    return [path for path in required if not path.exists()]


def enum_windows() -> list[tuple[int, str]]:
    user32 = ctypes.WinDLL("user32.dll")
    enum_windows_proc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user32.EnumWindows.argtypes = [enum_windows_proc, wintypes.LPARAM]
    user32.EnumWindows.restype = wintypes.BOOL
    user32.IsWindowVisible.argtypes = [wintypes.HWND]
    user32.IsWindowVisible.restype = wintypes.BOOL
    user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    user32.GetWindowTextLengthW.restype = ctypes.c_int
    user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.GetWindowTextW.restype = ctypes.c_int

    windows: list[tuple[int, str]] = []

    @enum_windows_proc
    def callback(hwnd, _lparam):
        if not user32.IsWindowVisible(hwnd):
            return True
        length = user32.GetWindowTextLengthW(hwnd)
        if length <= 0:
            return True
        buffer = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buffer, length + 1)
        title = buffer.value.strip()
        if title:
            windows.append((int(hwnd), title))
        return True

    user32.EnumWindows(callback, 0)
    return windows


def find_csfsim_window() -> tuple[int, str] | None:
    for hwnd, title in enum_windows():
        if any(keyword in title for keyword in CSFSIM_WINDOW_KEYWORDS):
            return hwnd, title
    return None


def bring_window_to_front(hwnd: int) -> bool:
    user32 = ctypes.WinDLL("user32.dll")
    user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.ShowWindow.restype = wintypes.BOOL
    user32.SetForegroundWindow.argtypes = [wintypes.HWND]
    user32.SetForegroundWindow.restype = wintypes.BOOL

    SW_RESTORE = 9
    user32.ShowWindow(hwnd, SW_RESTORE)
    return bool(user32.SetForegroundWindow(hwnd))


def launch_or_focus_csfsim(csfsim_path: Path, timeout_seconds: int) -> bool:
    found = find_csfsim_window()
    if found:
        hwnd, title = found
        print(f"[OK] 找到既有 CSFSIM 視窗: {title}")
        focused = bring_window_to_front(hwnd)
        if not focused:
            print("[WARN] Windows 未允許自動切到前景，請手動點選 CSFSIM 視窗。")
        return True

    print(f"[INFO] 啟動 CSFSIM: {csfsim_path}")
    subprocess.Popen([str(csfsim_path)], cwd=str(csfsim_path.parent))

    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        found = find_csfsim_window()
        if found:
            hwnd, title = found
            print(f"[OK] CSFSIM 視窗已開啟: {title}")
            focused = bring_window_to_front(hwnd)
            if not focused:
                print("[WARN] Windows 未允許自動切到前景，請手動點選 CSFSIM 視窗。")
            return True
        time.sleep(0.5)

    print(f"[WARN] 已啟動 CSFSIM，但 {timeout_seconds} 秒內未找到可見視窗。")
    return False


def run(argv: list[str]) -> int:
    args = parse_args(argv)

    print("[INFO] NHI HCA Login Helper")
    print("[INFO] 本工具不讀取、不保存、不代填 PIN。")
    reader_config = read_reader_config(args.reader_config)
    if args.medical_reader:
        reader_config = ReaderConfig(args.medical_reader, reader_config.health_card_reader, reader_config.source)
        print(f"[INFO] 使用 --medical-reader 覆蓋醫事/醫師卡 reader: {args.medical_reader}")
    else:
        print_reader_config(reader_config)

    missing = check_required_files(args.nhi_bin, args.csfsim_path)
    if missing:
        print("[ERROR] 缺少必要檔案:")
        for path in missing:
            print(f"  - {path}")
        return 1
    print("[OK] CSFSIM 與 HCA DLL 檔案檢查通過。")

    try:
        with SmartCardContext() as smart_card:
            readers = smart_card.list_readers()
            if readers:
                print("[OK] 偵測到 Smart Card reader:")
                for reader in readers:
                    print(f"  - {reader}")
            else:
                print("[ERROR] 找不到 Smart Card reader，請確認讀卡機連線與驅動。")
                return 2

            snapshots = smart_card.snapshot_readers(readers)
            print_reader_snapshots(snapshots, reader_config)
            if args.list_readers:
                return 0

            selected_reader, select_message = select_medical_reader(
                snapshots, args.medical_reader, reader_config
            )
            if selected_reader:
                print(f"[OK] 醫事卡 reader: {selected_reader}")
                print(f"[INFO] {select_message}")
            elif any(snapshot.present for snapshot in snapshots):
                if args.open_csfsim_anyway:
                    print(f"[WARN] {select_message}")
                    print("[WARN] 依 --open-csfsim-anyway 繼續開啟 CSFSIM，請人工確認 reader 設定。")
                    selected_reader = None
                else:
                    print(f"[ERROR] {select_message}")
                    print("[INFO] 若要只開啟 CSFSIM 人工檢查，請加上 --open-csfsim-anyway。")
                    return 6
            else:
                print(f"[INFO] {select_message}")

            if selected_reader is None and args.open_csfsim_anyway:
                pass
            else:
                reader, message = smart_card.wait_for_card(readers, args.timeout)
                if reader:
                    snapshots = smart_card.snapshot_readers(readers)
                    selected_reader, select_message = select_medical_reader(
                        snapshots, args.medical_reader, reader_config
                    )
                    if not selected_reader:
                        print_reader_snapshots(snapshots, reader_config)
                        print(f"[ERROR] {select_message}")
                        return 6
                    print(f"[OK] {message} 醫事卡 Reader: {selected_reader}")
                else:
                    print(f"[ERROR] {message}")
                    return 3
    except AttributeError:
        print("[ERROR] 此工具僅支援 Windows Smart Card API。")
        return 4
    except SCardError as exc:
        print(f"[ERROR] {exc}")
        return 5

    if args.dry_run:
        print("[OK] dry-run 完成，未啟動 CSFSIM。")
        return 0

    launch_or_focus_csfsim(args.csfsim_path, args.timeout)
    print("請確認已插入醫事人員卡，並在 CSFSIM 官方畫面手動輸入 PIN 完成驗 PIN/認證。")
    print("認證結果請由使用者或後續 HIS 流程確認；本工具不代理健保憑證認證。")
    return 0


def main() -> None:
    raise SystemExit(run(sys.argv[1:]))


if __name__ == "__main__":
    main()
