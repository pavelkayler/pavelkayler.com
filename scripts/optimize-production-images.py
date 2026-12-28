#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import re
from base64 import b64encode
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
from tempfile import NamedTemporaryFile

from PIL import Image, ImageChops, ImageOps, ImageStat

DIST = Path("dist")
ROOT = DIST / "media/images"
MIN_BYTES = 512 * 1024
MAX_EDGE = 4096
JPEG_QUALITY = 89
WEBP_QUALITY = 80
WEBP_METHOD = 4
MIN_SAVINGS_RATIO = 0.05
TEXT_SUFFIXES = {".js", ".html", ".css", ".json"}


def mib(value: int) -> str:
    return f"{value / 1024 / 1024:.1f} MiB"


def optimize_jpeg(path: Path) -> tuple[bool, int, int, tuple[int, int], tuple[int, int]]:
    before = path.stat().st_size

    with Image.open(path) as source:
        original_size = source.size
        image = ImageOps.exif_transpose(source)

        if image.mode not in {"RGB", "L"}:
            image = image.convert("RGB")

        if max(image.size) > MAX_EDGE:
            image.thumbnail((MAX_EDGE, MAX_EDGE), Image.Resampling.LANCZOS)

        output_size = image.size
        icc_profile = source.info.get("icc_profile")

        with NamedTemporaryFile(
            prefix=f".{path.name}.", suffix=".optimized.jpg", dir=path.parent, delete=False
        ) as handle:
            temp_path = Path(handle.name)

        try:
            save_options = {
                "format": "JPEG",
                "quality": JPEG_QUALITY,
                "optimize": True,
                "progressive": True,
            }
            if icc_profile:
                save_options["icc_profile"] = icc_profile

            image.save(temp_path, **save_options)
            after = temp_path.stat().st_size

            if after >= before or (before - after) / before < MIN_SAVINGS_RATIO:
                temp_path.unlink(missing_ok=True)
                return False, before, before, original_size, original_size

            os.replace(temp_path, path)
            return True, before, after, original_size, output_size
        except Exception:
            temp_path.unlink(missing_ok=True)
            raise


def make_webp(path: Path) -> tuple[Path | None, int, int]:
    before = path.stat().st_size
    output = path.with_suffix(".webp")

    # Compare against the shipped JPEG, but encode from the original to avoid
    # passing the photograph through two successive lossy compression steps.
    with Image.open(path.relative_to(DIST)) as source:
        image = ImageOps.exif_transpose(source)
        if image.mode not in {"RGB", "RGBA"}:
            image = image.convert("RGBA" if "A" in image.getbands() else "RGB")
        icc_profile = source.info.get("icc_profile")
        save_options = {
            "format": "WEBP",
            "quality": WEBP_QUALITY,
            "method": WEBP_METHOD,
        }
        if icc_profile:
            save_options["icc_profile"] = icc_profile
        image.save(output, **save_options)

    after = output.stat().st_size
    if after >= before * (1 - MIN_SAVINGS_RATIO):
        output.unlink(missing_ok=True)
        return None, before, before
    return output, before, after


def replace_production_references(replacements: dict[str, str]) -> dict[str, int]:
    hits = {source: 0 for source in replacements}
    for path in DIST.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        text = path.read_text("utf-8", errors="ignore")
        updated = text
        for source, target in replacements.items():
            count = updated.count(source)
            if count:
                hits[source] += count
                updated = updated.replace(source, target)
        if updated != text:
            path.write_text(updated, "utf-8")
    return hits


def optimize_previews() -> None:
    replacements: dict[str, str] = {}
    total_before = 0
    total_after = 0

    # Leave large zoom JPEGs, branding and social metadata alone.
    sources = sorted(
        p for p in ROOT.rglob("*")
        if p.suffix.lower() in {".jpg", ".jpeg", ".png"}
        and p.parent.name not in {"branding", "social"}
        and (
            p.name.startswith("hero-slide-") or "-cover-poster-" in p.name
            or p.parent.name in {"navigation", "contacts"}
            or "-640x" in p.name or "-1280x" in p.name
        )
    )
    with ThreadPoolExecutor(max_workers=3) as pool:
        for source, (output, before, after) in zip(sources, pool.map(make_webp, sources)):
            total_before += before
            total_after += after
            if output is not None:
                replacements[source.relative_to(DIST).as_posix()] = output.relative_to(DIST).as_posix()

    if not replacements:
        return

    hits = replace_production_references(replacements)
    missing = [source for source, count in hits.items() if count == 0]
    if missing:
        raise SystemExit(f"Missing production preview references: {', '.join(missing)}")

    saved = total_before - total_after
    print(
        f"Production WebP enabled for {len(replacements)} previews; "
        f"candidate bytes={mib(total_before)} -> {mib(total_after)}, saved={mib(saved)}."
    )


def placeholder(image: Image.Image, bounds: tuple[int, int], quality: int) -> str:
    image.thumbnail(bounds, Image.Resampling.LANCZOS)
    data = BytesIO()
    image.save(data, format="WEBP", quality=quality)
    return b64encode(data.getvalue()).decode("ascii")


def inline_home_placeholders() -> None:
    # Keep the tiny first paint of each photo in the Home document. It can
    # appear on a jump to any row without a network request or an extra <img>.
    rules = []
    for path in sorted(ROOT.glob("home/home-photo-*-640x*.jpg")):
        stem = re.fullmatch(r"(home-photo-\d+)-640x\d+", path.stem)
        if not stem:
            continue
        with Image.open(path.relative_to(DIST)) as source:
            encoded = placeholder(ImageOps.exif_transpose(source), (144, 216), 55)
        rules.append(
            f'.home-gallery-link[href*="/{stem[1]}-"] .placeholder'
            f'{{background-image:url(data:image/webp;base64,{encoded});background-size:cover}}'
        )
    index = DIST / "index.html"
    html = index.read_text("utf-8")
    style = '<style id="home-placeholders">' + "".join(rules) + "</style>"
    index.write_text(html.replace("</head>", style + "</head>", 1), "utf-8")
    print(f"Inlined {len(rules)} Home placeholders ({len(style)} HTML bytes).")


def inline_menu_placeholders() -> None:
    # Keep these small backgrounds with the route, including in-app navigation.
    for route, pattern in (("Works", "navigation/*-category-card-640x*.jpg"),
                           ("Contacts", "contacts/photographer-portrait-640x*.jpg")):
        stylesheet, = (DIST / "_app").glob(f"*/{route}Page.css")
        rules = []
        for path in sorted(ROOT.glob(pattern)):
            if route == "Works":
                album = path.name.split("-category-card-")[0]
                selector = f'.works-route .listing-link[href$="/{album}"]'
            else:
                selector = ".contacts-photo"
            with Image.open(path.relative_to(DIST)) as source:
                encoded = placeholder(ImageOps.exif_transpose(source), (144, 216), 55)
            rules.append(
                f'{selector} .placeholder'
                f'{{background-image:url(data:image/webp;base64,{encoded})}}'
            )
        with stylesheet.open("a", encoding="utf-8") as handle:
            handle.writelines(rules)
        print(f"Inlined {len(rules)} {route} placeholders ({sum(map(len, rules))} CSS bytes).")


def optimize_albums() -> None:
    # Each lazy route imports its own CSS, so the first frame of any row is
    # available on entry without fetching the other albums or individual tiles.
    replacements = {}
    brand_preloads = []
    for album in ("portraits", "projects", "brands"):
        stylesheet, = (DIST / "_app").glob(f"*/{album.capitalize()}Page.css")
        rules = []
        for index, path in enumerate(sorted(ROOT.glob(f"{album}/{album}-photo-*-640x*.jpg"))):
            stem = path.stem.rsplit("-", 1)[0]
            with Image.open(path.relative_to(DIST)) as source:
                image = ImageOps.exif_transpose(source)
                width, height = 400, round(400 * image.height / image.width)
                small = path.with_name(f"{stem}-{width}x{height}.webp")
                grid = image.resize((width, height), Image.Resampling.LANCZOS)
                grid.save(small, format="WEBP", quality=77,
                          icc_profile=source.info.get("icc_profile", b""))
                encoded = placeholder(image, (96, 180), 50)
            rules.append(
                f'.js-gallery-link[href*="/{stem}-"] .placeholder'
                f'{{background-image:url(data:image/webp;base64,{encoded})}}'
            )
            # The original 640px candidates use the imported 600w descriptor.
            preview = path.with_suffix(".webp")
            if not preview.exists():
                preview = path
            current = f"__BASE__{preview.relative_to(DIST).as_posix()} 600w"
            replacements[current] = f"__BASE__{small.relative_to(DIST).as_posix()} {width}w, {current}"
            if album == "brands" and index < 3:
                # At 46vw capped at 2x, the first row always uses 400px on phones up to 434px.
                brand_preloads.append(small.relative_to(DIST).as_posix())
        css = "".join(rules)
        with stylesheet.open("a", encoding="utf-8") as handle:
            handle.write(css)
        print(f"Added {len(rules)} {album} grid previews and placeholders ({len(css)} CSS bytes).")

    hits = replace_production_references(replacements)
    missing = [source for source, count in hits.items() if not count]
    if missing:
        raise SystemExit(f"Missing gallery srcset entries: {', '.join(missing)}")

    shell = DIST / "brands/index.html"
    html = shell.read_text("utf-8")
    base = re.search(r'src="([^"]*)/_app/[^"]+/site\.js"', html)[1]
    links = "".join(
        f'<link rel="preload" as="image" href="{base}/{path}" fetchpriority="high" '
        'media="(max-width: 434px), (min-width: 1025px) and (max-resolution: 1.25dppx)">'
        for path in brand_preloads
    )
    shell.write_text(html.replace("</head>", links + "</head>"), "utf-8")


def pixel_error(reference: Image.Image, encoded: Image.Image) -> float:
    return sum(ImageStat.Stat(ImageChops.difference(reference, encoded.convert("RGB"))).sum2)


def encode_phone_covers() -> dict[str, str]:
    # object-fit: cover already hides both sides on tall screens. Keep the
    # original pixel height and a wider area than the largest eligible viewport.
    directory = ROOT / "home"
    phone = directory / "phone"
    phone.mkdir(exist_ok=True)
    files = {}
    for source in sorted(directory.glob("hero-slide-*")):
        wide = source.with_suffix(".webp")
        if source.suffix not in (".jpg", ".png") or not wide.is_file():
            continue
        with Image.open(source.relative_to(DIST)) as original:
            image = ImageOps.exif_transpose(original)
            # Even offsets maintain chroma alignment. No resizing or second lossy pass.
            left = int((image.width - image.height * 2 / 3) / 4) * 2
            if left <= 0:
                continue
            box = (left, 0, image.width - left, image.height)
            crop = image.crop(box)
            reference = crop.convert("RGB")
            with Image.open(wide) as desktop:
                limit = pixel_error(reference, desktop.crop(box))
            stem = source.stem.rsplit("-", 1)[0]
            output = phone / f"{stem}-{crop.width}x{crop.height}.webp"
            # Compare the same pixels against the original. Increase quality
            # when the crop introduces more error than the current wide file.
            for quality in (82, 86, 90):
                crop.save(output, "WEBP", quality=quality, method=6,
                          icc_profile=original.info.get("icc_profile", b""))
                with Image.open(output) as encoded:
                    if pixel_error(reference, encoded) <= limit:
                        break
            else:
                output.unlink()
                continue
        if output.stat().st_size >= wide.stat().st_size:
            output.unlink()
            continue
        files[wide.name] = output.name
    return files


def optimize_phone_covers() -> None:
    media = "(max-width: 768px) and (max-aspect-ratio: 3/5)"
    files = encode_phone_covers()

    # Keep the native HTML preload in sync with JS. The first 16:9 slide has
    # a 2:3 phone crop, hence the intrinsic widths and sizes both scale by 3/8.
    def split_preload(match: re.Match) -> str:
        desktop = match[0]
        # If any first-slide candidate failed the size or quality check,
        # keep the wide set intact in both the HTML preload and the app.
        names = re.findall(r'hero-slide-01-\d+x\d+\.\w+', desktop)
        if not names or not all(name in files for name in names):
            for name in names:
                files.pop(name, None)
            return desktop

        def candidate(item: re.Match) -> str:
            name, width = item.groups()
            target = files[name]
            pixels = int(target.rsplit("-", 1)[1].split("x")[0])
            if pixels * 8 != int(width) * 3:
                raise ValueError(f"Unexpected first slide aspect ratio: {target}")
            return f"phone/{target} {pixels}w"
        mobile = re.sub(r'(hero-slide-01-\d+x\d+\.webp) (\d+)w', candidate, desktop)
        mobile = mobile.replace('imagesizes="100vw"', 'imagesizes="37.5vw"')
        return (mobile.replace("<link ", f'<link media="{media}" ', 1)
                + desktop.replace("<link ", f'<link media="not all and {media}" ', 1))

    home = DIST / "index.html"
    first, count = re.subn(r'<link [^>]*imagesrcset="[^"]*hero-slide-01-[^"]*"[^>]*>',
                           split_preload, home.read_text("utf-8"))
    if count != 1:
        raise SystemExit("Expected one Home slide preload")
    manifest = json.dumps({"media": media, "files": files}, separators=(",", ":"))
    config = f'<script type="application/json" id="phone-covers">{manifest}</script>'
    mobile_video = DIST / "media/video/mobile/projects-cover.mp4"
    for shell in DIST.rglob("*.html"):
        html = first if shell == home else shell.read_text("utf-8")
        if mobile_video.is_file():
            html = html.replace("<html ", f'<html data-mobile-video="{mobile_video.name}" ', 1)
        shell.write_text(html.replace("</head>", config + "</head>", 1), "utf-8")
    print(f"Generated {len(files)} full-height phone covers.")


def main() -> None:
    if not ROOT.is_dir():
        raise SystemExit(f"Production image directory not found: {ROOT}")

    candidates = sorted(
        (
            path
            for path in ROOT.rglob("*")
            if path.is_file()
            and path.suffix.lower() in {".jpg", ".jpeg"}
            and path.stat().st_size >= MIN_BYTES
        ),
        key=lambda path: path.stat().st_size,
        reverse=True,
    )

    if candidates:
        total_before = sum(path.stat().st_size for path in candidates)
        total_after = total_before
        changed = 0
        resized = 0

        print(
            f"Optimizing {len(candidates)} production JPEGs >= {mib(MIN_BYTES)} "
            f"with quality={JPEG_QUALITY}, max edge={MAX_EDGE}px."
        )

        for index, path in enumerate(candidates, 1):
            did_change, before, after, original_size, output_size = optimize_jpeg(path)
            if did_change:
                changed += 1
                total_after -= before - after
                if output_size != original_size:
                    resized += 1
                print(
                    f"[{index}/{len(candidates)}] {path.relative_to(ROOT.parent)}: "
                    f"{mib(before)} -> {mib(after)}; "
                    f"{original_size[0]}x{original_size[1]} -> {output_size[0]}x{output_size[1]}"
                )

        saved = total_before - total_after
        print(
            f"Production JPEG optimization complete: changed={changed}/{len(candidates)}, "
            f"resized={resized}, candidate bytes={mib(total_before)} -> {mib(total_after)}, "
            f"saved={mib(saved)}."
        )
    else:
        print("No production JPEG files need optimization.")

    optimize_previews()
    inline_home_placeholders()
    inline_menu_placeholders()
    optimize_albums()
    optimize_phone_covers()


if __name__ == "__main__":
    main()
