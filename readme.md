# Khirbet As-Sar Excavations Project Website

## Description
Khirbet As-Sara Excavations Project website created for the Faculty of Archaeology of Warsaw University.

## **Important**
Before deploying the page on a hosting server remove from the head of each html the following code:

```html
<script> 
const isLocal = window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1";
const baseTag = document.createElement("base");
baseTag.href = isLocal ? "/" : "/Khirbet_As-Sar_website/";
document.head.appendChild(baseTag);
</script>
```

## Features
- Responsive design

## FlexSearch indexing workflow

Only HTML files whose `<head>` contains `flex-search-index="true"` are included in
the static search index. The current indexed pages are marked this way in the
project root and in `temp/html_to_process`.

To update the index:

1. Edit the indexed HTML file.
2. Copy it to `temp/html_to_process` if necessary.
3. Run `python flexsearch_json_generator.py` from the `temp` directory.
4. Copy the generated HTML files and `pages.json` to their deployment locations.

Existing generated IDs are preserved. New IDs continue above the highest
numeric ID found in the input HTML files and the existing `pages.json`. Files
without the `flex-search-index` attribute are left unchanged and excluded from
the index.

## Technologies
- HTML, CSS, JavaScript, Bootstrap
- Static search module based on Flexsearch
- PhotoSwipe npm for images display handling
- Potree pointcloud engine for 3D pointcloud presentation, placed on RC Cloudflare storage

## Other information
- This website is static
- There are minor SCSS customizations of bootstrap, mostly color related
- There's no cookie consent module because there's no tracking of any information
- There's no SEO-optimization

## Contact
- Author: Przemysław Kuczyński
- https://github.com/PanKuczy/
- Email: paleblue.design@mailbox.org