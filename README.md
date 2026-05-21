# CODEX-CSFSIM

健保 CSFSIM 醫事人員卡登入輔助工具。

這個專案用來協助診所電腦自動檢查 NHI/HCA 元件、偵測 Smart Card reader、處理 Reader 0 / Reader 1 可能被 CSFSIM 自動切換的情況，並開啟或喚醒 `CSFSIM.EXE`。

> 安全限制：本工具不讀取、不保存、不代填 PIN。醫事人員卡 PIN 必須由本人在 CSFSIM 官方畫面手動輸入。

## 檔案

- `nhi_hca_login_helper.py`：主要 Python 工具。
- `run_nhi_hca_login_helper.bat`：Windows 雙擊執行用批次檔。
- `nhi-medical-login/`：Codex Skill，記錄健保醫事登入與排錯流程。

## 系統需求

- Windows
- Python 3.10 以上
- 已安裝健保讀卡機控制軟體
- 預設 NHI 路徑：
  - `C:\NHI\BIN\csfsim.exe`
  - `C:\NHI\INI\ReaderCFG0.ini`

## 快速使用

在 PowerShell 執行：

```powershell
python nhi_hca_login_helper.py --dry-run
```

列出 reader 狀態：

```powershell
python nhi_hca_login_helper.py --list-readers
```

正式開啟或喚醒 CSFSIM：

```powershell
python nhi_hca_login_helper.py --open-csfsim-anyway
```

也可以直接雙擊：

```text
run_nhi_hca_login_helper.bat
```

## Reader 0 / Reader 1 自動處理

工具會讀取：

```text
C:\NHI\INI\ReaderCFG0.ini
```

並依照 `HPC_ReaderName` 判斷醫事/醫師卡 reader。

如果 CSFSIM 自動切換 reader，導致設定的醫事卡 reader 沒有卡片，工具會自動掃描其他 reader：

- 只有另一個 reader 有卡：自動改用該 reader。
- 多個 reader 都有卡：停止並要求人工指定，避免誤把健保卡當醫事卡。

人工指定 reader：

```powershell
python nhi_hca_login_helper.py --medical-reader "Generic EMV Smartcard Reader 1"
```

## 日常操作流程

1. 插入醫事人員卡。
2. 執行 `run_nhi_hca_login_helper.bat`。
3. 工具偵測 reader 與卡片位置。
4. 工具開啟或喚醒 CSFSIM。
5. 在 CSFSIM 官方畫面手動輸入 PIN。
6. 完成認證後，再執行 HIS/VFP 健保流程。

## 常用參數

```text
--dry-run              只檢查檔案與 reader，不啟動 CSFSIM
--list-readers         列出 Smart Card reader 與卡片狀態
--medical-reader       指定醫事卡所在 reader 名稱片段
--open-csfsim-anyway   即使 reader 設定異常，也仍開啟 CSFSIM 供人工檢查
--timeout              等待卡片或視窗的秒數，預設 60
```

## 注意事項

- 不要把 PIN 寫進程式、批次檔、環境變數或設定檔。
- 如果 Windows 只看得到一台 reader，但 CSFSIM 顯示兩台，請先檢查讀卡機連線、驅動、CSFSIM 設定與 Smart Card 服務。
- 如果 CSFSIM 跑在背景但看不到視窗，請查看右下角系統列是否有健保讀卡機控制軟體圖示。
