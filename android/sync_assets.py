#!/usr/bin/env python3
"""Extract DeepFocus ML weights from extension JS bundles into Android assets."""
import json
import pathlib
import sys


def parse_js_const(path: pathlib.Path) -> dict:
    raw = path.read_text(encoding="utf-8")
    payload = raw.split("=", 1)[1].strip().rstrip(";")
    return json.loads(payload)


def main() -> None:
    android_dir = pathlib.Path(__file__).resolve().parent
    repo_root = android_dir.parent
    assets_dir = android_dir / "app" / "src" / "main" / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)

    bundle_js = repo_root / "extension" / "bundle.js"
    if not bundle_js.is_file():
        raise FileNotFoundError(f"Missing {bundle_js}")
    attention = parse_js_const(bundle_js)
    out_attention = assets_dir / "attention.json"
    out_attention.write_text(
        json.dumps(attention, separators=(",", ":"), ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"Wrote {out_attention} ({out_attention.stat().st_size} bytes)")

    # Optional neural page model (Tanh MLP) from extension/page_data.js or CLI arg
    candidates = []
    if len(sys.argv) > 1:
        candidates.append(pathlib.Path(sys.argv[1]))
    candidates.append(repo_root / "extension" / "page_data.js")
    page_js = next((p for p in candidates if p.is_file()), None)
    if page_js is not None:
        page_net = parse_js_const(page_js)
        out_page = assets_dir / "page_net.json"
        out_page.write_text(
            json.dumps(page_net, separators=(",", ":"), ensure_ascii=False),
            encoding="utf-8",
        )
        print(f"Wrote {out_page} ({out_page.stat().st_size} bytes) from {page_js}")
    else:
        print("Notice: page_data.js not found; app will use linear halaman fallback from attention.json")


if __name__ == "__main__":
    main()
