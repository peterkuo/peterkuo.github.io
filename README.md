# Tools and software

[Open the projects home page](https://peterkuo.github.io/) · [Browse webApps](https://peterkuo.github.io/webApps/) · [Get BlinkView for Windows](https://peterkuo.github.io/BlinkView/)

Choose the full webApps directory, open an individual tool directly, or follow the BlinkView link. Use the language menu to change labels. A supported `?lang=` value applies for this visit. With no manual choice the page uses your primary browser language, with English as the fallback.

The home page is a directory of websites. On iOS use Safari's Share menu to add a bookmark to the Home Screen. On Android use Add to Home screen in the browser menu. Use Ctrl+S, ⌘S or the help dialog to save a self-contained HTML directory. It keeps the links and languages offline. Opening the linked websites or downloading software requires a connection. Each app handles its own offline mode. There is intentionally no root-scoped service worker.

## Privacy

The root page remembers a manual language choice locally. Only the live top-level home page sends a page view to [GoatCounter](https://www.goatcounter.com/help/privacy). The request uses a fixed page path and title, an origin-only referrer policy and no search terms or query parameters from the page. It does not track clicks. The saved HTML copy omits the counter. The root site does not inject analytics into linked projects.

## Build and deployment

Use Python 3.11 or later with the standard library. Run `python -m unittest -v`, then `python build.py`. The build reads public GitHub repository metadata and public Pages content. Preview with `python -m http.server 8100 --bind 127.0.0.1 --directory dist`.

A push to main, a manual run or the daily GitHub Actions schedule at 03:27 UTC builds and publishes only the four files in dist. GitHub schedules can be delayed. [GitHub can disable schedules after 60 days without repository activity](https://docs.github.com/en/actions/managing-workflow-runs-and-deployments/managing-workflow-runs/disabling-and-enabling-a-workflow). Check **Actions → Refresh project index** if updates stop. Re-enable the workflow if necessary and use **Run workflow** to refresh immediately.

- The [sitemap index](https://peterkuo.github.io/sitemap-index.xml) references individual same-origin URL sets. [Supplement](https://peterkuo.github.io/sitemap.xml) covers the root and eligible project home pages missing from their own maps.
- The build checks public project Pages on this account under their original paths. It skips the root repository, private projects, redirects, home pages excluded by robots metadata and external canonical destinations. A new project without a dedicated sitemap gets its homepage indexed in the submission file. Add a standard sitemap in the project to expose deeper URLs. A sitemap does not guarantee search inclusion.
- The public [webApps source](https://github.com/peterkuo/webApps) supplies translated tool names and order under the MIT license. No remote script is executed by the build. New sites outside that catalog use their repository names until listed.
- Keep both search verification tags in the static head. Do not store account credentials here.

Built by TaiOne, a pen name that sounds like Taiwan. I hope you enjoy these tools and get to like Taiwan a little more, too. [MIT license](LICENSE).
