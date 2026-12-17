# agent-config

用一個 repo 管理 Claude Code 與 Codex 的個人設定：全域指令、skills、subagent。規則只寫一份，由 `deploy.py` 部署到兩個工具各自讀取的位置，改動都有 git 歷史可查。

這是範本，`instructions/` 裡的規則只是範例，請換成自己的。

## 第一次使用

需要 Python 3.9 以上，不用安裝其他套件。目前只在 macOS 測過。

1. **建立自己的 repo**。在這個範本的 GitHub 頁面按「Use this template」→「Create a new repository」，Owner 選自己，可見性選 Private。不要直接 clone 範本來改，否則 push 時會把你的個人規則推到範本。
2. **clone 自己的 repo 到固定位置**。skill 是用 symlink 連到這個資料夾，之後搬動資料夾連結會失效。
3. **改 `instructions/shared.md` 與 `instructions/claude.md`**。把 `<…>` 換成自己的內容，用不到的段落刪掉。已經有 `~/.claude/CLAUDE.md` 或 `~/.codex/AGENTS.md` 的話，先把要留的規則搬進來。
4. **看會改到什麼**。這一步不會動到你的設定：

   ```bash
   ./deploy.py check
   ```

5. **部署**：

   ```bash
   ./deploy.py apply
   ```

   原本就存在的檔案會顯示 `existing`，不會被覆蓋。確認要留的內容都搬進來源後，再指定要覆蓋的檔案；舊版會存到 `.backup/`：

   ```bash
   ./deploy.py apply --force ~/.claude/CLAUDE.md
   ```

6. **開新的 session**，新規則才會讀到。

## 內容

| 路徑 | 內容 | 部署方式 |
| --- | --- | --- |
| `instructions/shared.md` | Claude 與 Codex 共用的全域指令 | 複製 |
| `instructions/claude.md` | 只給 Claude 的全域指令，接在共用段後面 | 複製 |
| `claude/agents/` | Claude subagent。範例 `reader-check`：用讀者的眼睛檢查草稿 | 複製 |
| `skills/<name>/` | 自寫 skills。範例 `wait-what`：輸入 `/wait-what`，請 Claude 把剛剛那段重講一次 | symlink |

每個檔案部署到哪裡，以 `deploy.py` 開頭的 `COPIES`、`LINKS` 為準。

## 日常

- **改指令或 subagent**：改這裡的來源，跑 `check` 看差異，跑 `apply`，再 commit。
- **改 skill**：直接改 `skills/<name>/`，存檔就生效，再 commit。
- **新增 skill**：放進 `skills/<name>/`，在 `LINKS` 加一行，跑 `apply`。要給 Codex 用的，先確認不依賴 Claude 專屬的工具或 frontmatter。
- **新增 subagent**：放進 `claude/agents/`，在 `COPIES` 加一行，跑 `apply`。
- **移除 skill 或 subagent**：刪掉對照表那一行，再手動刪除已部署的連結或檔案。
- **放在工作 repo 裡、但不進它版控的個人規則**：放 `repo-local/<repo>/`，照 `COPIES` 裡註解掉的範例加一行，並把檔名加進該 repo 的 `.git/info/exclude`。

## `check` 的狀態

| 狀態 | 意思 | 怎麼做 |
| --- | --- | --- |
| `ok` | 已經同步 | 不用處理 |
| `missing` | 還沒部署 | 跑 `apply` |
| `outdated` | 來源改過，還沒部署 | 跑 `apply` |
| `existing` | 使用這個 repo 之前就有的檔案 | 把要留的內容搬進來源，再用 `--force` |
| `edited` | 部署出去的副本被直接改過 | 把要留的改動搬回來源，再用 `--force` |
| `conflict` | 位置被別的檔案或連結佔用 | 看括號裡的原因，手動處理 |
| `skipped` | 這台電腦沒有那個工具的資料夾，例如沒裝 Codex | 不用處理 |

## 指令檔用複製、skill 用 symlink 的原因

- Claude Code 對指到專案外的 rule symlink，只載入沒有 `paths` 的規則。
- Cowork 會跳過 symlink 的 `~/.claude/CLAUDE.md`，以及指到工作目錄外的 import。
- Skill 資料夾的 symlink，Claude Code 與 Codex 都支援。

## 不要放進來的東西

API key、token、密碼，以及 Claude 或 Codex 的登入與 settings 檔。規則填了公司網址或內部流程後，repo 請設成 private。
