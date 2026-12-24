"""The 3D avatar beside the chat.

Put one .vrm file per character in avatars/:
    avatars/Sarah.vrm      used for the character named Sarah
    avatars/default.vrm    used for characters without their own
With neither, the built-in sample avatar is shown.

The page itself is avatar_page/index.html. It watches ELIZA's audio player
and moves the avatar's mouth to whatever is playing.
"""
import html
import mimetypes
from pathlib import Path
from urllib.parse import quote

from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parent
PAGE_DIR = ROOT / "avatar_page"
AVATARS_DIR = ROOT / "avatars"

# Some Windows PCs label .js files as plain text, and browsers then refuse to run them
mimetypes.add_type("text/javascript", ".js")

# Goes in ELIZA's page: remembers the player that spoke last, so the avatar can follow it
HEAD = """<script>
(() => {
  const play = HTMLMediaElement.prototype.play;
  HTMLMediaElement.prototype.play = function () {
    window.elizaVoice = this;
    return play.call(this);
  };
})();
</script>"""


def find_model(character_name):
    for name in (character_name, "default"):
        path = AVATARS_DIR / f"{name}.vrm"
        if name and path.resolve().parent == AVATARS_DIR.resolve() and path.is_file():
            return path
    return PAGE_DIR / "sample.vrm"


def frame(character_name):
    """HTML that shows this character's avatar."""
    url = html.escape(f"/avatar/?character={quote(character_name or '', safe='')}")
    return (f'<iframe src="{url}" title="3D avatar" '
            'style="width: 100%; height: 520px; border: 0; border-radius: 16px; display: block;"></iframe>')


def add_routes(server):
    @server.get("/avatar-model")
    def avatar_model(character: str = ""):
        # no-cache: the browser rechecks the file, so a replaced avatar shows up straight away
        return FileResponse(find_model(character), media_type="model/gltf-binary",
                            headers={"Cache-Control": "no-cache"})

    server.mount("/avatar", StaticFiles(directory=PAGE_DIR, html=True))
