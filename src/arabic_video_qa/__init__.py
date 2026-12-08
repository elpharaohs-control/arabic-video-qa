"""Arabic short-news video quality checks."""

from .checks import CheckResult, Profile, evaluate_probe
from .textcheck import check_captions

__all__ = ["CheckResult", "Profile", "check_captions", "evaluate_probe"]
__version__ = "0.1.0"
