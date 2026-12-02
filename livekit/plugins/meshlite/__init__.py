"""MeshLite avatar plugin for LiveKit Agents.

See https://console.meshlite.io for the web SDK that renders the avatar.
"""

from livekit.agents import Plugin

from .api import DEFAULT_API_URL, MeshLiteError
from .avatar import (
    DEFAULT_SAMPLE_RATE,
    SESSION_BUSY_ERROR,
    SESSION_FAILED_ERROR,
    SESSION_LIMIT_ERROR,
    SESSION_TOKEN_RPC,
    SET_LANGUAGE_RPC,
    AvatarSession,
)
from .languages import MESHLITE_LANGUAGES, spoken_language_of
from .log import logger
from .version import __version__

__all__ = [
    "DEFAULT_API_URL",
    "DEFAULT_SAMPLE_RATE",
    "MESHLITE_LANGUAGES",
    "SESSION_BUSY_ERROR",
    "SESSION_FAILED_ERROR",
    "SESSION_LIMIT_ERROR",
    "SESSION_TOKEN_RPC",
    "SET_LANGUAGE_RPC",
    "AvatarSession",
    "MeshLiteError",
    "__version__",
    "spoken_language_of",
]


class MeshLitePlugin(Plugin):
    def __init__(self) -> None:
        super().__init__(__name__, __version__, __package__, logger)


Plugin.register_plugin(MeshLitePlugin())
