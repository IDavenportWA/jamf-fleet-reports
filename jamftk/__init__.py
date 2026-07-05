"""jamftk — a small toolkit for automating Jamf Pro fleet operations."""

from .client import JamfClient, JamfAuthError
from .config import JamfConfig

__all__ = ["JamfClient", "JamfAuthError", "JamfConfig"]
__version__ = "0.1.0"
