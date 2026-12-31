#!/usr/bin/env python3
"""Resolve the latest Encrust release and update the Flatpak manifest.

Source of truth: GitHub API for vvvlladimir/Encrust releases/latest. Each
release carries official Linux .deb packages and official .mcpb extensions
(GUI + CLI + MCP server). Both are pinned as extra-data by URL, SHA-256 and
size. When the version changes (or --force is passed), rewrite the managed
block, VERSION and the AppStream release entry.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import pathlib
import re
import urllib.request

API_URL = "https://api.github.com/repos/vvvlladimir/Encrust/releases/latest"
BEGIN = "      # BEGIN encrust-assets"
END = "      # END encrust-assets"
ARCHES = ("x86_64", "aarch64")


def set_output(key: str, value: str) -> None:
    path = os.environ.get("GITHUB_OUTPUT")
    if path:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(f"{key}={value}\n")
    print(f"{key}={value}")


def fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "encrust-flatpak-publisher"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def render_sources(version: str, assets: dict) -> str:
    lines = [
        BEGIN,
        "      # Managed by scripts/resolve-release.py from the publish workflow: official",
        "      # Encrust GUI/CLI .deb + official MCP .mcpb, URL + SHA-256 + size pinned.",
    ]
    for arch in ARCHES:
        for suffix, filename in (("deb", "encrust.deb"), ("mcpb", "encrust.mcpb")):
            name = f"encrust-linux-{arch}.{suffix}"
            asset = assets.get(name)
            if not asset:
                raise SystemExit(f"resolve-release: missing release asset {name}")
            url = asset.get("browser_download_url", "")
            size = asset.get("size")
            digest = asset.get("digest") or ""
            sha = digest.split(":", 1)[1] if digest.startswith("sha256:") else ""
            if not re.fullmatch(r"[0-9a-f]{64}", sha):
                raise SystemExit(f"resolve-release: no sha256 digest for {name}")
            if not url.startswith("https://") or not isinstance(size, int) or size <= 0:
                raise SystemExit(f"resolve-release: invalid metadata for {name}")
            lines += [
                "      - type: extra-data",
                f"        filename: {filename}",
                "        only-arches:",
                f"          - {arch}",
                f"        url: {url}",
                f"        sha256: {sha}",
                f"        size: {size}",
            ]
    lines.append(END)
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", default="io.github.ysolo.Encrust.yml")
    parser.add_argument("--version-file", default="VERSION")
    parser.add_argument("--metainfo", default="io.github.ysolo.Encrust.metainfo.xml")
    parser.add_argument("--api-url", default=API_URL)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    release = fetch_json(args.api_url)
    if release.get("draft") or release.get("prerelease"):
        raise SystemExit("resolve-release: latest release is a draft/prerelease")
    tag = str(release.get("tag_name", "")).strip()
    version = tag[1:] if tag.startswith("v") else tag
    if not re.fullmatch(r"[0-9A-Za-z._+-]+", version):
        raise SystemExit(f"resolve-release: invalid version: {tag!r}")

    assets = {a.get("name"): a for a in release.get("assets", []) if isinstance(a, dict)}
    new_block = render_sources(version, assets)

    manifest_path = pathlib.Path(args.manifest)
    manifest = manifest_path.read_text(encoding="utf-8")
    pattern = re.compile(re.escape(BEGIN) + r".*?" + re.escape(END), re.DOTALL)
    if not pattern.search(manifest):
        raise SystemExit(f"resolve-release: managed block not found in {manifest_path}")
    updated_manifest = pattern.sub(lambda _m: new_block, manifest, count=1)

    version_path = pathlib.Path(args.version_file)
    current = version_path.read_text(encoding="utf-8").strip() if version_path.exists() else ""
    set_output("version", version)
    if version == current and updated_manifest == manifest and not args.force:
        set_output("changed", "false")
        print(f"Encrust {version} is already pinned; nothing to do.")
        return 0

    manifest_path.write_text(updated_manifest, encoding="utf-8")
    version_path.write_text(version + "\n", encoding="utf-8")

    metainfo_path = pathlib.Path(args.metainfo)
    if metainfo_path.exists() and version != current:
        metainfo = metainfo_path.read_text(encoding="utf-8")
        today = dt.datetime.now(dt.timezone.utc).date().isoformat()
        release_line = f'    <release version="{version}" date="{today}"/>'
        updated_meta = re.sub(
            r'\s*<release version="[^"]*" date="[^"]*"/>',
            "\n" + release_line,
            metainfo,
            count=1,
        )
        if updated_meta != metainfo:
            metainfo_path.write_text(updated_meta, encoding="utf-8")

    set_output("changed", "true")
    print(f"Pinned Encrust {version}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
