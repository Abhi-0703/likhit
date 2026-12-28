"""Record the Hindi version of each demo result, so the website can read it aloud with no server.

    python -m bench.voice_site
"""

import json
import subprocess
import tempfile
from pathlib import Path

from bench.make_case import voice_line

WEB = Path(__file__).parent.parent / "web"
VOICE = "kavya_hi_conversational"


def spoken(line: dict) -> str:
    """What is read aloud: what the document says, then the question to ask."""
    return " ".join(filter(None, [line["headlineLocal"], line["ask"] and line["ask"]["local"]]))


def main() -> None:
    text = (WEB / "case-data.js").read_text()
    data = json.loads(text[text.index("{"):text.rindex("}") + 1])
    for line in data["lines"]:
        with tempfile.NamedTemporaryFile(suffix=".wav") as wav:
            wav.write(voice_line(spoken(line), VOICE))
            wav.flush()
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav.name, "-map_metadata", "-1",
                            "-b:a", "48k", str(WEB / line["speech"])], check=True)
        print(line["speech"], spoken(line))


if __name__ == "__main__":
    main()
