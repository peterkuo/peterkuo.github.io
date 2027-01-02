# 根站交接

## v016 iPhone 捷徑館獨立入口

在首頁 Tier 1（`.flagships`）新增與 BlinkView、Typing Studio 並列的第三張獨立入口卡「iPhone 捷徑館」（`https://peterkuo.github.io/shortcuts/?lang=<lang>`），含 7 語在地化文案、iOS 圖示與 JSON-LD `hasPart` 標記；桌面三欄、行動版自動單欄收合，不更動 `build.py` 的 `FEATURED` 以免與 `webApps` 目錄收錄衝突。

## v014 分類數自動更新

沿用首次收錄通知與每日 03:27 UTC 排程。建置讀取 webApps 的公開清單、app.js 分類與 directory-view.js 預設分類。棋類含妙手，特級大師只計 -master。麻將與紙牌取聯集。公開資料缺失時中止建置，保留上一版。若清單調整 computeTags 或資料格式，需同步核對 build.py 的 category_counts。

## v013 主站品牌

頁首與分頁標題保留 AI for All，AI 4A11 獨立為頁尾前的 SVG 海報。建置時由公開目錄計算總數、地區數與各國專用款數。棋類 33、大師 AI 9、麻將與紙牌 45、PDF 與文件 36 依 webApps v219 核對，後續分類異動需另核對。

## v012 繁中教師入口

- 已完成 v011 待辦。「40 分鐘教案與教材包」直達 `/typing-studio/teachers/zh-tw/`，其餘語系維持 `/typing-studio/teachers/`。
- Chrome 模擬 390、768、1280 CSS px 切換繁中、英文、日文，確認連結隨語系切換。從繁中入口點進教案，教師包 HTML、離線練習檔、注音指法圖 SVG 皆回應 HTTP 200。

## v011 多語盲打

- 繁中推薦卡與注音按鈕直達 `/typing-studio/?lang=zh-TW&kb=zhuyin`，其他語系保留原語言入口。繁中教師專頁尚未上線，先連教學指南。確認 `/typing-studio/teachers/zh-tw/` 內容可用後再調整入口與測試。
- 12 項單元測試通過，完整建置確認總索引含多語盲打。Chrome 模擬 390、768、1280 CSS px 切換繁中、英文、日文，點擊確認注音練習。未做行動裝置實機測試。

## 2026-12-22 主站索引與正式清單

- 依 R044 第 2 版 #2694 及批次 #492，無範本快照，人工核對共用原文 b06c8aa574cd 與根站例外。使用者確認首次公開收錄包含必要的主站索引資料部署，清單外網站須另准。本次核准三庫本機驗收後各自提交及推送，主站只部署 dist，不操作搜尋後台。
- 由 webApps 正式清單決定工具名單，保留 BlinkView、webApps、根站及 typing-test-zh 直接首頁。首次補 focus-clock 和 same-frame。缺來源、排除頁、異常移除或過期提交中止部署。自動流程使用既有 pages.yml 的 directory_sha 輸入，保留每日排程，無差異略過部署。僅更新資料不升程式版號。
- 本機 11 項測試通過，四個產物核對 27 款工具、28 份子 Sitemap、根站補充 2 筆，共 507 個相異網址。發布後以相應 Actions、正式站及 R044 回條為準。

## 根站 v001 交接

2026-12-20。使用者同意沿用 webApps，建立獨立的公開根站，Git 及 GH 另經確認。目標為 peterkuo/peterkuo.github.io、main、Pages 的 GitHub Actions 來源。只同步網站入口與搜尋索引。工具目錄仍由 webApps 維護，個別專案不變。根站是目錄外的靜態導覽，不安裝全域快取，也不對其他站傳送追蹤碼。

## 來源和更新

- home.html 為靜態首頁與簡單的語言選單。text.json 提供 18 種入口文字。build.py 僅從同一作者的公開 webApps 目錄和 locales.js 擷取公開名稱及次序。配色、入口圖示及版面在範本內自製，字型由系統提供，授權見 LICENSE。全頁可存成單檔，不需載入遠端字體。沒有其他專案的私人設定或金鑰。
- 先用 README 的測試和建置指令。GitHub Actions 每日 03:27 UTC 以及 main 推送或手動啟動時重建。透過 GitHub REST 分頁列出啟用 Pages 的公開專案，核對 peterkuo.github.io 的專案子路徑。正式上線的專案依其原有 Sitemap 納入，沒有有效 Sitemap 的先列可索引首頁。第三方網域、尚未發布及 noindex 不強行收錄。子站只要維持標準 XML 路徑即可。
- sitemap-index.xml 供 Google 與 Bing 提交，robots.txt 指向這份索引。不要移除 home.html 的 google-site-verification 和 msvalidate.01。使用官方後台當次為根站提供的公開 HTML 標籤。部署與後台擁有權、提交、抓取、個別網頁收錄分開驗收。發布後查閱雙方後台與 Actions 部署紀錄，不依靜態文件判定即時狀態。
- 本機驗收時 25 個既有專案，24 份子站 Sitemap，另補根站與 typing-test-zh 首頁，共 429 個不同網址。八項測試通過，涵蓋分頁、排除、子索引、補列及切回子站 Sitemap、來源錯誤與統計範圍。瀏覽器模擬 390 px 及桌面，切換 18 語和每語 23 個直接連結，已核對繁中 BlinkView 入口及說明。未做手機實機或各站功能測試。
- 本機測試清單登記 pagesHome。登錄不影響公開工具清單。後續重建時核對公開目錄標記以及語言資料格式。若 Actions 失敗，保留上次部署，修正原因後手動重跑。GoatCounter 僅允許根站的簡單瀏覽計數，其他站後台由各專案管理。
