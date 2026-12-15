import sys
from pathlib import Path

CHATBOT = Path(__file__).resolve().parent.parent
for p in (CHATBOT / "tools", CHATBOT, CHATBOT.parent / "tools"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
