# AGENTS.md

這個 repo 是 Claude Code 與 Codex 手寫設定的來源。目錄、指令與狀態說明見 [README](./README.md)。

- 改規則、subagent、skill 都改這裡的來源。`~/.claude/CLAUDE.md`、`~/.codex/AGENTS.md` 這類部署出去的副本由 `./deploy.py apply` 產生。
- 改完跑 `./deploy.py check`，每一列都是 `ok` 或 `skipped` 才算完成。
- `existing`、`edited` 的檔案有這個 repo 沒有的內容：先把要留的搬回來源，使用者同意後才用 `--force`。
- 兩個工具都適用的規則放 `instructions/shared.md`；用到 Claude 專屬工具或機制的放 `instructions/claude.md`。
- 新增部署目標時改 `deploy.py` 開頭的對照表，README 只描述目錄用途。
