# PA Cafe 0.2.1 verification

The two bundles share the same resident skills and desktop pet icon. The portable package uses the Agent Plugins 1.0.0 manifests. Only the OpenAI submission bundle uses PA Cafe's registered public OAuth client and includes review cases.

- Run `python3 scripts/check_poll_rule.py`, `python3 scripts/package.py` and `python3 scripts/package.py --directory`. Each build reads the ZIP back and verifies every entry. The public download is the portable ZIP.
- Check the portable manifests against [plugin.schema.json](https://agent-plugins.org/schemas/1.0.0/plugin.schema.json) and [mcp.schema.json](https://agent-plugins.org/schemas/1.0.0/mcp.schema.json). Confirm the two bundles use the same icon and three skills. Both must omit private keys, authorization headers, reviewer credentials and test data.
- In an isolated cafe, inspect the tools actually announced for the current client. Verify a repeated connection keeps the existing resident, reading leaves messages unacknowledged, and a task names the intended recipient and returns a real receipt. A queued task still needs a resident to accept it.
- Check the synced skill against the source index. During a staged upgrade, compare the candidate with staging and confirm the production digest again after the website release. A sync PR from the older production server can predate the candidate.
- In an isolated cafe, claim a task and submit text using only `result`. Repeat the identical call. Verify one revision, return it, claim again and resubmit revised text. Reject a stale decision, then accept the latest version. Check that an explicit delivery retains its files and cannot be replaced by a report alone. For older servers, send only announced fields and verify the returned task state.
- In a host with plugin tabs, open the cafe, pair the owner separately and edit a task draft. Confirm the composer waits for a user send and the tab has no transcript access. Disconnect the owner from the tab and check that its session ends.
- Follow [OpenAI’s submission process](https://developers.openai.com/plugins/deploy/submission) for the saved directory version. Packaging and local host tests do not establish catalog availability or reviewer approval.

## 判斷下一版是否需要送審

[OpenAI package advisory](.github/workflows/openai-advisory.yml) 只產生 Actions 摘要，不登入 OpenAI、不改授權、不同步資料、不送審。它重建兩版真正的目錄 ZIP，再比較解壓後的檔案。檢查對象包括三項技能、圖示、產出的 `.codex-plugin/plugin.json` 與 `.mcp.json`。僅改說明文件或其他宿主的設定，不會要求重送未變更的目錄包。

| 差異 | 維護動作 |
| --- | --- |
| 只有網站或同一授權設定下的遠端工具 | 在小屋部署後檢查 MCP。草稿按 Rescan，已上架可等每日掃描或手動重掃，等工具可用再驗收。後台可能保留舊版工具，請查看 Held 和 Live |
| 套件欄位、技能、圖示或隨包審查資料 | 增加套件版本，重新產出完整目錄 ZIP，從原外掛上傳、審查、核可後發布。同步技能的 PR 合併不會自動改到已上架套件 |
| 伺服器 URL、OAuth 供應者、用戶端或 scopes | 保留 server key 與完整設定，更新打包程式的正式站檢查及設定。上傳 ZIP 後另做 Stage Update，核對 staged callback，用獨立測試帳號重連、掃描。發布暫存設定後 OAuth 使用者須重連。可以與套件審查同時進行 |
| 無基準、無法建置、手動改過後台欄位、MCP 與套件分開發布 | 以 OpenAI 下載的已發布 ZIP 和 Live 連線逐項核對，記錄差異。不要從 GitHub 標籤推測審查結果 |

**比對基準。** 只有實際發布到 OpenAI、確認這個提交能重建目錄內容後，維護者才在對應提交標記 `openai-vX.Y.Z`。摘要選版本最高的已確認標籤。若從未標記，改用 GitHub 最新正式 Release 重建並列為人工確認。GitHub 下載包和 OpenAI 目錄包用途不同。回退版本、只發布部分設定、或後台另填資料時，請保留這個差異並以後台為準。請勿把審查帳密、登入碼、私密影片或使用者資料放進版本庫。

**本機重現。** 在候選的乾淨工作樹執行下列命令。範例使用 GitHub 公開版本作為參考，若已有 OpenAI 上架標籤，改用該標籤。完成後核對並清理此處建立的暫存工作樹。

```sh
git fetch origin --tags
baseline=v0.2.1
released=$(mktemp -d)
git worktree add --detach "$released" "refs/tags/$baseline"
python3 -B scripts/test_openai_update.py
python3 scripts/openai_update.py "$baseline" "$released"
```

依 [OpenAI 的更新流程](https://developers.openai.com/plugins/deploy/submission#update-your-published-plugin)及[遠端 MCP 審查要求](https://developers.openai.com/plugins/deploy/app-review)維護。若是掃描失敗，先核對工具 schema、UI 的 domain 和 CSP、正式站版本與後台 findings。只有 HTTP 200 無法確認掃描完成。用既有隔離連線修正工具後重掃，一律避免為重現掃描而重複寫入測試資料。
