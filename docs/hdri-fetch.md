# Optional Poly Haven HDRI downloads

`python tools/fetch_assets.py --slug studio_small_09 --resolution 1k` is an
explicit optional network operation. It contacts the official
[Poly Haven API](https://polyhaven.com/our-api) and its documented HDRI download
host. Rendering, validation and GNM export do not run this downloader.

The downloader accepts simple asset slugs, selects a reported HDRI format
and resolution, and validates HTTPS origins and paths before every redirect.
If the requested resolution is unavailable, the fallback is named with its
actual resolution. Metadata responses and download sizes are bounded; files
are streamed in 1 MiB chunks and compared to the API's size and MD5 before
replacing the destination. The existing file is preserved on failed transfer,
checksum mismatch or failed replacement. Destination symlinks and directories
are rejected. The CC0 note is written separately after a successful download;
this is not an atomic multi-file transaction.

Poly Haven's [asset license](https://polyhaven.com/license) is CC0 and the
utility identifies Poly Haven as its source. The MD5 check detects transfer
mismatches against the HTTPS metadata; it does not independently authenticate
artwork, validate the image decoder, or establish suitability for a scene.
Tests use mocked responses and synthetic non-image bytes only; no external
HDRI is fetched or bundled by the tests.
