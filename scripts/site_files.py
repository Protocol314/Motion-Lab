"""Shared public-site files and safe enumeration for Cloudflare staging."""

from pathlib import Path
import stat

from scripts.package import checked_path


REQUIRED_FILES = ("index.html", "library.html", "repository.html", "repository.css",
                  "repository.js", "repository-highlight.js", "library-redesign.css", "app.js", "home.js", "home.css",
                  "preview.js", "catalog.json", "catalog-index.json", "catalog-stats.json",
                  "catalog-browse.json", "home-transition.json", "home-transition.glsl", "home-featured.json",
                  "performance.js", "favicon.ico")
REDIRECT_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <meta name="referrer" content="strict-origin-when-cross-origin">
  <meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'self'; base-uri 'none'; form-action 'none'">
  <meta http-equiv="refresh" content="0;url=./dist/index.html">
  <title>Motion Lab</title>
  <script src="./redirect.js"></script>
</head>
<body><a href="./dist/index.html">Open Motion Lab</a></body>
</html>
"""
REDIRECT_JS = """'use strict';
const destination = new URL('./dist/index.html', location.href);
destination.search = location.search;
destination.hash = location.hash;
location.replace(destination.href);
"""


def collect_dist_files(root):
    """Reject links and special files before publishing the public dist tree."""
    root = Path(root).absolute()
    base = root / "dist"
    if not stat.S_ISDIR(checked_path(base, root).st_mode):
        raise ValueError("The static website directory is missing")
    files, pending = [], [base]
    while pending:
        current = pending.pop()
        info = checked_path(current, root)
        if stat.S_ISDIR(info.st_mode):
            pending.extend(current.iterdir())
        elif stat.S_ISREG(info.st_mode) and info.st_nlink == 1:
            files.append(current)
        else:
            raise ValueError("Static site source must contain ordinary files without links")
        if current != base and current.name.startswith("."):
            raise ValueError("Hidden files and directories are not published")
    return sorted(files)
