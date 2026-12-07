"""lpuapi — a tiny, unofficial Python client for the LPU Touch backend.

Personal-use, your-own-account-only client for the APIs that the LPU Touch
mobile app talks to. Not affiliated with or endorsed by Lovely Professional
University. See the README for the ethics bit (there is an ethics bit).
"""
from .client import LPUClient, Session

__all__ = ["LPUClient", "Session"]
__version__ = "0.1.0"
