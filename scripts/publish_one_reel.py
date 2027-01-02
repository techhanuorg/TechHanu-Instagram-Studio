"""Publish the single rendered Reel for the explicitly requested upload."""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from publisher import (ROOT_DIR, resolve_ig_account_id, resolve_graph_base_url,
                       upload_assets_to_release, publish_to_instagram)


def main():
    output = ROOT_DIR / "output"
    plan = json.loads((output / "production_plan.json").read_text(encoding="utf-8"))
    if not plan["edit"]["voice_provider"].startswith("openvoice-v2:"):
        raise RuntimeError("The Reel must use the reference voice.")
    reel = output / "reel.mp4"
    if not reel.is_file() or reel.stat().st_size == 0:
        raise RuntimeError("Rendered Reel is missing.")
    token = os.environ["INSTAGRAM_ACCESS_TOKEN"].strip()
    gh_token = os.environ["GITHUB_TOKEN"].strip()
    if not token or not gh_token:
        raise RuntimeError("Publishing credentials are missing.")
    ig_id = resolve_ig_account_id(False)
    caption = (output / "caption.txt").read_text(encoding="utf-8").strip()
    files = [reel]
    cover = output / "thumbnail.png"
    if cover.is_file():
        files.append(cover)
    urls = upload_assets_to_release(files, os.environ["GITHUB_REPOSITORY"], gh_token)
    media_id = publish_to_instagram(fmt="reel", url_map=urls, caption=caption,
                                    ig_id=ig_id, token=token, base_url=resolve_graph_base_url(token))
    print(f"Published one Reel. Instagram media ID: {media_id}")


if __name__ == "__main__":
    main()
