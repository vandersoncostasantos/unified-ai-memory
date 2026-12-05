# ABOUTME: Parser registry for all message parsers.
# ABOUTME: Automatically imports and registers all available parsers.

from .clawdbot import ClawdbotParser
from .claude_code import ClaudeCodeParser
from .cc_mirror import CCMirrorParser
from .opencode import OpenCodeParser
from .antigravity import AntigravityParser
from .cursor import CursorAgentParser
from .cursor_vscdb import CursorVSCDBParser

# Export all parsers
__all__ = [
    "ClawdbotParser",
    "ClaudeCodeParser",
    "CCMirrorParser",
    "OpenCodeParser",
    "AntigravityParser",
    "CursorAgentParser",
    "CursorVSCDBParser",
]

# Registry of all parsers
ALL_PARSERS = [
    ClawdbotParser(),
    ClaudeCodeParser(),
    CCMirrorParser(),
    OpenCodeParser(),
    AntigravityParser(),
    CursorAgentParser(),
    CursorVSCDBParser(),
]
