# 根站 v001 交接

2026-12-20。使用者同意沿用 webApps，建立獨立的公開根站，Git 及 GH 另經確認。目標為 peterkuo/peterkuo.github.io、main、Pages 的 GitHub Actions 來源。只同步網站入口與搜尋索引。工具目錄仍由 webApps 維護，個別專案不變。根站是目錄外的靜態導覽，不安裝全域快取，也不對其他站傳送追蹤碼。

## 來源和更新

- home.html 為靜態首頁與簡單的語言選單。text.json 提供 18 種入口文字。build.py 僅從同一作者的公開 webApps 目錄和 locales.js 擷取公開名稱及次序。配色、入口圖示及版面在範本內自製，字型由系統提供，授權見 LICENSE。全頁可存成單檔，不需載入遠端字體。沒有其他專案的私人設定或金鑰。
- 先用 README 的測試和建置指令。GitHub Actions 每日 03:27 UTC 以及 main 推送或手動啟動時重建。透過 GitHub REST 分頁列出啟用 Pages 的公開專案，核對 peterkuo.github.io 的專案子路徑。正式上線的專案依其原有 Sitemap 納入，沒有有效 Sitemap 的先列可索引首頁。第三方網域、尚未發布及 noindex 不強行收錄。子站只要維持標準 XML 路徑即可。
- sitemap-index.xml 供 Google 與 Bing 提交，robots.txt 指向這份索引。不要移除 home.html 的 google-site-verification 和 msvalidate.01。使用官方後台當次為根站提供的公開 HTML 標籤。部署與後台擁有權、提交、抓取、個別網頁收錄分開驗收。發布後查閱雙方後台與 Actions 部署紀錄，不依靜態文件判定即時狀態。
- 本機驗收時 25 個既有專案，24 份子站 Sitemap，另補根站與 typing-test-zh 首頁，共 429 個不同網址。八項測試通過，涵蓋分頁、排除、子索引、補列及切回子站 Sitemap、來源錯誤與統計範圍。瀏覽器模擬 390 px 及桌面，切換 18 語和每語 23 個直接連結，已核對繁中 BlinkView 入口及說明。未做手機實機或各站功能測試。
- 本機測試清單登記 pagesHome。登錄不影響公開工具清單。後續重建時核對公開目錄標記以及語言資料格式。若 Actions 失敗，保留上次部署，修正原因後手動重跑。GoatCounter 僅允許根站的簡單瀏覽計數，其他站後台由各專案管理。
