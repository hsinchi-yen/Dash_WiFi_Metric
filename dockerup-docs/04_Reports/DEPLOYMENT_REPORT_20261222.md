# 正式機修正報告：Log Upload 上傳大檔回 HTTP 413

日期：2026-12-22 ・ 正式機 `sit@10.20.31.40:/mnt/md127/WIFI_YFP_DashBoard` ・ 版本仍為 `new_e12b23d`（只改 nginx 設定，未換映像）

## 1. 原因

`dockerup-essential/nginx/default.conf` 的 `client_max_body_size 10m` 對所有路徑生效。超過 10 MB 的 zip（例：`5101-261001045.zip` 23.5 MB）
或資料夾分批（每批最多 500 檔／50 MB）在 nginx 就被回 413，請求沒有到 API。API 本身的上限是 512 MB（`config.UPLOAD_MAX_UPLOAD_BYTES`）。

## 2. 變更（15:21）

| 項目 | 內容 |
|---|---|
| 新增 | `location /api/log-upload/`：`client_max_body_size 512m`、`proxy_request_buffering off`、`proxy_read_timeout 600s`；其他路徑維持 10m |
| 檔案 | `dockerup-essential/nginx/default.conf` 與 `releases/new_e12b23d/nginx/default.conf`（sha256 `b07bb108…`） |
| 套用 | `docker exec wifitest-nginx nginx -t` 通過後 `nginx -s reload`；api、PostgreSQL、Grafana、pixi-test、iw-solo-pixi 都沒有重啟 |
| 備份 | `DB_backups/nginx_fix_20261222/default.conf.live`、`default.conf.release_new_e12b23d`（sha256 `20c0182b…`） |

切回：把備份複製回上述兩個位置，再執行 `docker exec wifitest-nginx nginx -s reload`。

## 3. 驗證

| # | 項目 | 結果 |
|---|---|---|
| 1 | 修正前 `POST /api/log-upload/analyze` 11 MB | 413（nginx） |
| 2 | 修正後 23.5 MB zip（multipart）到 `/analyze`、16 MB 到 `/folder/…/files` | 401（未登入）＝已通過 nginx 送到 API |
| 3 | 其他 API 11 MB（`/api/ask`） | 仍為 413（上限只對上傳放寬） |
| 4 | `/`、`/api/meta`、`/health` | 200 |
| 5 | 在 api 容器內用同一份 zip 跑 `upload.Receiver`（不寫資料庫） | 3,445 檔中 3,440 個 log 收下、3,439 台；5 個 `_TERMINATED.txt` 依檔名規則略過（`not_log_name`）；未觸及任何上限 |

## 4. 資料夾層級

不需要改。zip 模式逐一處理壓縮檔內每個成員，不論在第幾層資料夾，只取檔名比對 log 格式（例：
`5101-261001045/TN410 5101-261001045 A/wifi_stress_log_20261203/*.txt`）；zip 中的 zip 最多兩層（`UPLOAD_ZIP_DEPTH`）。
資料夾模式由瀏覽器遞迴列出所有子資料夾的檔案，伺服器同樣只看檔名。
