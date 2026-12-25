# 資料庫：AI 用量紀錄

只存 AI 的用量與估計花費，不存問題、回答、命盤或 IP。排盤不需要資料庫；沒有資料庫時只有 AI 停用（開發環境改記在記憶體）。

以下指令都在 `backend/` 執行，語法為 PowerShell。密碼只放環境變數或不受 Git 追蹤的 `.env`，`MUST NOT` 寫進檔案、對話或議題。

## 兩個帳號

| 帳號 | 用途 | 權限 |
|---|---|---|
| 擁有者（例如 `hbof_owner`） | migration、備份、還原 | 擁有資料表 |
| `hbof_app` | 網站執行時 | 只能讀取、新增、更新 `ai_usage`；不能刪除紀錄或改結構 |

## 第一次建立

1. 以管理者建立執行期帳號，每台伺服器一次（`psql` 需 14 版以上）：

   ```powershell
   $env:HBOF_DB_APP_PASSWORD = '<執行期密碼>'
   psql -h 127.0.0.1 -U <管理者> -d <資料庫> -f migrations/app_role.sql
   ```

2. 以擁有者執行 migration：

   ```powershell
   $env:HBOF_DATABASE_URL = 'postgresql://<擁有者>:<密碼>@127.0.0.1:5432/<資料庫>'
   uv run --no-sync python -m hbof.shared.database migrate
   uv run --no-sync python -m hbof.shared.database version
   ```

3. 把網站的 `HBOF_DATABASE_URL` 設為 `hbof_app` 的連線，再啟動網站。密碼含特殊字元時須先做 URL 編碼。

`version` 顯示目前與程式需要的版本；相同時結束代碼為 0，不同為 1，連不上為 2。網站啟動時也會檢查，版本不符或連不上就停用 AI，排盤照常；修好後須重新啟動網站。

## 用 Docker Compose

在根目錄的 `.env` 設定 `HBOF_DB_OWNER_PASSWORD`、`HBOF_DB_APP_PASSWORD`、`HBOF_AI_ENABLED=true`、`ANTHROPIC_API_KEY`，以及 `HBOF_DATABASE_URL=postgresql://hbof_app:<執行期密碼>@database:5432/hbof`。第一次啟動資料庫時會自動建立 `hbof_app`。

```powershell
docker compose --profile ai up -d --wait database
$env:HBOF_DATABASE_URL = 'postgresql://hbof_owner:<擁有者密碼>@database:5432/hbof'
docker compose run --rm calendar python -m hbof.shared.database migrate
Remove-Item Env:HBOF_DATABASE_URL
docker compose --profile ai up --build
```

## 新增 migration

新增 `NNN_名稱.sql` 與回滾用的 `NNN_名稱.down.sql`，並把 `hbof/shared/database/migrations.py` 的 `SCHEMA_VERSION` 改為 NNN。已套用過的檔案不再修改。

## 回滾

`rollback --yes` 復原最近一個 migration，**連同資料一起刪除**。目前只有 001，所以會刪除所有用量紀錄，本月與本小時的花費也會歸零，等於重新開放額度。執行前 `MUST` 先停用 AI（`HBOF_AI_ENABLED=false` 並重新啟動）、完成備份，並由負責人確認。

```powershell
uv run --no-sync python -m hbof.shared.database rollback --yes
```

## 備份與還原

`pg_dump`、`pg_restore` 須在 `PATH` 中，版本不低於伺服器。以擁有者的 `HBOF_DATABASE_URL` 執行：

```powershell
uv run --no-sync python scripts/usage_backup.py backup D:\backup\hbof-usage.dump
uv run --no-sync python scripts/usage_backup.py restore D:\backup\hbof-usage.dump
uv run --no-sync python scripts/usage_backup.py drill
```

- `restore` 只能還原到沒有資料表的資料庫，不會覆蓋既有資料；新的伺服器須先建立 `hbof_app`。
- `drill` 是演練：備份後還原到暫時的資料庫，逐筆比對再刪除。帳號須能建立資料庫；請在 AI 停用時執行，否則新增的紀錄會讓比對不同。

## 執行資料庫測試

測試每次都建立並刪除自己的 `hbof_test_*` 資料庫與帳號，不會動到其他資料庫。可以使用電腦上既有的 PostgreSQL：先以管理者執行一次

```sql
CREATE ROLE hbof_test LOGIN CREATEDB CREATEROLE PASSWORD '<測試密碼>';
```

再設定並執行：

```powershell
$env:HBOF_TEST_DATABASE_URL = 'postgresql://hbof_test:<測試密碼>@127.0.0.1:5432/postgres'
uv run --no-sync pytest tests/integration/test_ai_usage.py tests/integration/test_database_migrations.py
```

同一台伺服器已經有 `hbof_app` 時，另外執行 `GRANT hbof_app TO hbof_test WITH ADMIN OPTION;`。

沒有設定 `HBOF_TEST_DATABASE_URL` 時，這些測試在本機標示為略過，不算通過；在 CI 則直接失敗。
