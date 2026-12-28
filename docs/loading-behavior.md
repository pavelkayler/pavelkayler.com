# Current first-screen startup, then native lazy loading

The startup screen waits for the current route's code, first-screen images and
Oswald text faces. The Home HTML shell preloads the responsive first slide before
React starts. The down arrow is inline SVG, and social icon fonts can finish after
entry. Covered albums prime the poster and Brands primes its first row. A final DOM
check promotes and decodes any additional visible images before the startup mask
disappears. Retry and explicit partial entry still handle
genuine first-screen errors; the timer does not silently report failed resources as
ready.

During startup, lazy images hold their URL in data-deferred-src so the browser's
lookahead cannot compete with the cover. The viewport check assigns visible URLs.
As the cover appears, the first pair of Home photographs starts at high priority.
The lookahead observer assigns the remaining URLs.
Browsers without IntersectionObserver fall back to native lazy loading.
The responsive selector uses the real pixel width encoded in
maintained filenames (for example 640x912) instead of the old Wfolio layout descriptors
(600w/1240w/1880w), preventing unnecessary jumps to the next, much larger variant.
One shared IntersectionObserver per scroll container promotes images to eager
within two container heights below the viewport. Root margins update on resize.
The photo wrappers reserve their column width and aspect ratio before download.
Desktop gallery tiles target 320 CSS pixels so 2x displays use the 640px previews.
Portraits, Projects and Brands each load a separate stylesheet with small WebP
backgrounds for every tile. A fast jump shows those previews while the requested
rows decode. Grid selection caps pixel density at 2x and includes a 400px WebP
variant for narrow columns. The lightbox still starts at 640px or larger.

On Home, the feed picks the smallest file covering the CSS column width, even on
high-density screens. The cover and PhotoSwipe still use the full responsive set.
The production Home document includes small WebP backgrounds for all eight photo
placeholders. They remain visible until the corresponding preview decodes.
The slider stops scheduling new slides when less than half the cover is visible.

On Works and Contacts, the HTML shell starts the page module, its stylesheet and
the 640px photos early at matching viewport widths. Larger layouts let the
responsive selector choose the file. The menu, initial loader and rendered
photos use the same size rules and cap pixel density at 1x. The same Works cards
on Home reuse these files. Each page carries tiny WebP backgrounds in its own
stylesheet. On mobile, Works waits only for the first card and any other cards
visible during the final viewport check.

After entry, only routes without album backgrounds warm automatically (two speculative
queue slots). Hover, focus or pointer-down can request a destination's first screen.
Save-Data/2G disables automatic speculation. There is no
automatic full-album background download. The slider prepares only its next slide and
keeps the current slide if the next cannot be fetched. PhotoSwipe selects a source
for the displayed width and updates it on zoom. The largest image remains available
via the link without a separate full-size fetch on every click. Video covers display a poster
immediately and use native muted inline playback only while on screen after startup.
Reduced motion keeps the poster.

The initial loader fades out over 100ms after the same resource and decode checks.
Each HTML shell preloads Oswald Latin 400/700. Works and Contacts also preload
Cyrillic. Direct album entries request the route module, shared gallery code,
route stylesheet and matching poster or first Brands row early. The four social
icons are embedded in portfolio-layout.css. To rebuild the subset from the bundled
Brands font, use FontTools with Brotli and encode the resulting WOFF2 as base64:

```sh
python -m fontTools.subset assets/fonts/font-awesome/fontawesome-brands-400.woff2 --unicodes=U+F16D,U+F2C6,U+F189,U+F167 --flavor=woff2 --output-file=icons.woff2
```

For portrait viewports up to 768px wide with a width/height ratio at most 3/5,
the phone-covers manifest maps each selected Home slide to a centered WebP crop.
It preserves the full source height and leaves extra width for object-fit.
The original wide variant stays available on rotation. The Projects cover has
a separate 720p mobile encode at up to 768px. On Save-Data or 2G connections,
the first slide and posters stay still until a tap on the cover.

Production media processing leaves tracked source photographs untouched. JPEGs above
512 KiB are re-encoded progressively at quality 89 when that saves at least five percent.
The build encodes WebP at quality 80 from the original 640px and 1280px previews,
slider images, posters, cards and contact portraits. When this saves at least five
percent compared with the production file, HTML and bundle references switch together.
Manifest files remain available at their original URLs.

The preload cache holds at most 32 image handles, not all source/zoom media. Layouts,
routing and portable CSS fades are unchanged. There is no route overlay for already
prepared destinations and no all-site startup gate.

The old video-only Service Worker is no longer registered or awaited. We unregister
only its exact script URL asynchronously. Its compatibility file and existing video
cache remain for older still-open tabs; no other registrations or caches are cleared.
New playback uses original URLs and does not rely on Cache Storage.

An instant scrollbar jump or a very slow connection may still outrun lazy loading.
Tests record startup file bytes and server timing as measurements, not universal speed
promises. Physical-device memory and network conditions need separate tests.
