"""pofish — POSIX shell to fish shell converter."""

__version__ = "0.1.0"

from .converter import convert_text, convert_line
from .detector import is_posix_script

__all__ = ["__version__", "convert_text", "convert_line", "is_posix_script"]
