# 正式機修正報告：2.4G 平均吞吐量異常（451966856）

日期：2026-12-23 ・ 正式機 `sit@10.20.31.40:/mnt/md127/WIFI_YFP_DashBoard` ・ 版本 `new_e12b23d` → `new_33a4ea7`

## 1. 現象與原因

趨勢頁的 2.4G 平均：工單 5101-261001045 顯示 451966856，全部工單顯示 19995513，其他工單正常。

全庫只有一筆異常：`test_record.id = 160012`（SN 513126400403，2026-12-17 08:41:51，PASS，經 Log Upload 於 12-22 寫入）。
該台 2.4G iperf 途中出現 `Connection reset by peer`，iperf 在下一秒印出 64 位元計數器溢位的數值：

```
[SUM] 23.00-24.00 sec  17592186044416 MBytes  147573952589676 Mbits/sec
```

`log_parser.py` 把這一行當成正常樣本，該台 avg_24g 變成 1.55×10¹² Mbps，拉高了工單與全廠平均。

## 2. 變更

| 項目 | 內容 |
|---|---|
| 程式（`a730516`） | `log_parser.py`：單秒樣本超過 `MAX_PLAUSIBLE_MBPS = 10000` 時捨棄並記 warning。Web 上傳、維護重掃、桌面上傳工具共用此檔 |
| 測試 | `tests/unit_log_parser.py`（8 項），已加入 `run_all.sh` 與 `tests/README.md` |
| nginx（`33a4ea7`） | 12-22 已上線的 `/api/log-upload/` 512 MB 設定補進版本控制，新版本與現行設定一致 |
| 資料 | id 160012 只改 2.4G 五欄，由該筆 `raw_log` 以修正後的 parser 重算：avg 1553410027271 → 11.37、min 0、max 147573952589676 → 32.6、std → 11.34、samples 95 → 94。修改前整列備份：`DB_backups/fix_tp_overflow_20261223/test_record_160012_before.csv`；其後手動 refresh `mv_unit` |

## 3. 部署

1. 備份 `DB_backups/predeploy_20261223_101509/`（test_record 78,030 筆），緊接著擷取正式機 golden 40 組回應。
2. 在正式機以該備份跑 `tests/db_compat.sh`：**COMPATIBLE: every step passed**。
3. 建 `wifitest-api:rel-new_33a4ea7`、`releases/new_33a4ea7/`，`switch.sh check` 通過後 `switch.sh new_33a4ea7`：api、nginx 重建，PostgreSQL、Grafana、pixi-test、iw-solo-pixi 未動。

切回：`releases/switch.sh new_e12b23d`（資料修正不受影響；要還原該列請用上述 CSV）。

## 4. 驗證

| 範圍 | 修正前 2.4G 平均 | 修正後 |
|---|---|---|
| 工單 5101-261001045（3,439 台） | 451966856.69 | 17.22 |
| 全部工單（77,718 台） | 19995513.35 | 18.2 |

全庫 avg / max 超過 1000（2.4G）或 3000（5G）的紀錄：0 筆。`/health` ok，api log 無錯誤。

## 5. 待辦

桌面上傳工具（`dist/` 的執行檔）內含舊版 `log_parser.py`。2026-12-23 決定：**桌面上傳工具棄用，不重新打包**；log 一律經 Web 的 Log Upload 寫入。
