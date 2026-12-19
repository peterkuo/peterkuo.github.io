# 根站交接規則

這是 peterkuo.github.io 的靜態導覽及搜尋站長驗證入口，獨立於各 Web App。先讀 README、docs/HANDOFF.md、現有本機 webapp-kit 通用發布規則與工作區狀態。修改前確認實作，預覽後另確認 Git 和 GH。保留作者原有工作。

- 只發布 dist，首頁不註冊全站 Service Worker、不搬移工具、不覆寫子專案、既有驗證或統計。入口本身不列入 webApps 工具清單，以免形成循環。不要從其他專案複製驗證碼。
- 根站僅在正式網域的根路徑，依已確認的 taione 站台計一次瀏覽。資料來源只用公開資料，不對私人倉庫或本機清單做自動發布。保留原始碼、MIT 與致謝，TaiOne 只做作者署名。
- 每次發布原始碼前按遠端基準遞增 home.html 的 APP_VERSION，執行 python -m unittest -v 和 python build.py，檢查 dist 中的鏈結與四個檔案。排程更新公開資料不變更產品程式版號。不得把產物、本機路徑、密鑰或個資加入版本庫。
