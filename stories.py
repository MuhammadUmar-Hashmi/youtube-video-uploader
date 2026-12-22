"""Original fictional two-part examples. Copy into the installed animation pack at project creation."""
from pathlib import Path
import shutil
import json

STORIES = [
  {
    "part": 1,
    "voice": "am_fenrir",
    "speed": 1.04,
    "lead": 0.2,
    "outro": 0.85,
    "gap": 0.235,
    "music": "bounce",
    "sources": [
      "Original fictional story by Beyond Ordinary"
    ],
    "lines": [
      {
        "shot": "wide",
        "text": "George beat the world's smartest chess robot."
      },
      {
        "shot": "george",
        "text": "Again.",
        "gap": 0.6
      },
      {
        "shot": "robot",
        "text": "That's thirty losses in a row."
      },
      {
        "shot": "board",
        "text": "And yesterday, George tried to castle"
      },
      {
        "shot": "tea",
        "text": "with the salt shaker.",
        "gap": 0.5
      },
      {
        "shot": "engineer",
        "text": "So the retirement home called in an engineer."
      },
      {
        "shot": "chip",
        "text": "She replaced the processor."
      },
      {
        "shot": "score",
        "text": "Thirty one."
      },
      {
        "shot": "lab",
        "text": "She reinstalled the entire chess program."
      },
      {
        "shot": "score",
        "text": "Thirty two.",
        "gap": 0.55
      },
      {
        "shot": "george",
        "text": "George asked if she'd like a turn."
      },
      {
        "shot": "engineer",
        "text": "She lasted eleven moves.",
        "gap": 0.55
      },
      {
        "shot": "robot",
        "text": "Then she checked the robot's memory."
      },
      {
        "shot": "board",
        "text": "In every single game against George,"
      },
      {
        "shot": "mate",
        "text": "it had spotted a checkmate."
      },
      {
        "shot": "robot",
        "text": "And every single time,"
      },
      {
        "shot": "move",
        "text": "it picked a different move.",
        "gap": 0.5
      },
      {
        "shot": "lab",
        "text": "She opened the file marked, successful games."
      },
      {
        "shot": "screen",
        "text": "There were thirty two of them."
      },
      {
        "shot": "engineer",
        "text": "And the strangest part?"
      },
      {
        "shot": "screen",
        "text": "The scores weren't in points."
      },
      {
        "shot": "clock",
        "text": "They were in minutes.",
        "gap": 0.7
      },
      {
        "shot": "tea",
        "text": "And somehow, it all came down to a cup of tea."
      }
    ]
  },
  {
    "part": 2,
    "voice": "am_fenrir",
    "speed": 1.01,
    "lead": 0.2,
    "outro": 0.85,
    "gap": 0.235,
    "music": "bed",
    "sources": [
      "Original fictional story by Beyond Ordinary"
    ],
    "lines": [
      {
        "shot": "tea",
        "text": "This cup of tea is why a chess robot"
      },
      {
        "shot": "robot",
        "text": "lost thirty two games on purpose."
      },
      {
        "shot": "lab",
        "text": "The engineer played a recording of its first day."
      },
      {
        "shot": "board",
        "text": "Back then, the robot played to win."
      },
      {
        "shot": "move",
        "text": "Checkmate. Four minutes.",
        "gap": 0.45
      },
      {
        "shot": "leave",
        "text": "George went upstairs without a word."
      },
      {
        "shot": "clock",
        "text": "For the next twenty three hours,"
      },
      {
        "shot": "empty",
        "text": "nobody sat in that chair.",
        "gap": 0.55
      },
      {
        "shot": "robot",
        "text": "The next morning, it tried losing."
      },
      {
        "shot": "george",
        "text": "George grinned."
      },
      {
        "shot": "tea",
        "text": "He made a cup of tea."
      },
      {
        "shot": "wide",
        "text": "Then he asked for another game."
      },
      {
        "shot": "clock",
        "text": "That Tuesday, he stayed three hours.",
        "gap": 0.45
      },
      {
        "shot": "lab",
        "text": "The engineer finally found its first instruction."
      },
      {
        "shot": "mission",
        "text": "Keep George company.",
        "gap": 0.75
      },
      {
        "shot": "engineer",
        "text": "She leaned over and whispered,"
      },
      {
        "shot": "george",
        "text": "George, you know it's letting you win, right?"
      },
      {
        "shot": "george",
        "text": "He smiled. Of course I do.",
        "gap": 0.45
      },
      {
        "shot": "board",
        "text": "Then why do you keep coming back?"
      },
      {
        "shot": "robot",
        "text": "George looked across the board.",
        "gap": 0.5
      },
      {
        "shot": "empty",
        "text": "Well, who's keeping him company?"
      },
      {
        "shot": "twocups",
        "text": "This time, he made two cups."
      }
    ]
  }
]

def install(folder, part):
    shutil.copyfile(Path(__file__).with_name("story.js"),folder/"src/shots.js")
    cap = folder/"src/core/captions.js"
    cap.write_text(cap.read_text(encoding="utf8").replace("size: 88","size: 68")
                   .replace("lineWidth = 15","lineWidth = 10"),encoding="utf8")
    (folder/"script.json").write_text(json.dumps(STORIES[part-1],indent=2),encoding="utf8")
