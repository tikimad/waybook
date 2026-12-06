# Social sharing and WeChat acceptance

Social crawlers usually inspect the initial static HTML. Put title, description, canonical URL, `og:type`, `og:url`, `og:title`, `og:description`, `og:image`, image type/dimensions/alt, and a compatible Twitter card in `<head>`. Keep canonical and OG values synchronized with the final absolute HTTPS public URL. The share image must be a dedicated 1080×1080 JPEG under 300000 bytes; `check_share.py` verifies the local file and corresponding metadata.

When authorized and network access is available, run `check_share.py ... --online`. It performs anonymous GET requests for the public page and image and checks response status, content type and metadata parity. Authentication walls, redirects to login, inaccessible images, or a different HTML head mean the static check is not accepted.

A successful anonymous GET or valid OG tags do not prove WeChat's in-app card rendering or refresh cache. Share the final public URL in WeChat and inspect the card title, description, image crop and destination on a real client as a separate acceptance check. If native share behavior or SDK signing is specifically requested, read the platform integration reference first. Default builds do not call the WeChat JS-SDK and do not require signing secrets.

## Optional WeChat JS-SDK integration

Only add this path if the user specifically needs native share setup beyond a crawler card. Use the account's authorized configuration and existing permissioned connection. Restrict the JS-safe domain in the WeChat account settings. Obtain the SDK signature from a server endpoint authorized by the user; do not expose the app secret or generate signatures in browser code. After the page receives configuration, call `wx.ready` and `wx.updateAppMessageShareData` with the title, description, link and image URL. For timeline sharing, configure its title, link and image; the timeline card does not use a description. Handle SDK errors without blocking the static page. If account permission, domain setup or signing service is unavailable, keep the static OG path and state that native SDK setup remains unverified. Never introduce these credentials or calls by default.
