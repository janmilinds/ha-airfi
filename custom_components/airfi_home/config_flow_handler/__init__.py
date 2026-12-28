"""Config flow of the integration; `config_flow.py` in the integration's root re-exports the handler."""

from .config_flow import AirfiConfigFlowHandler

__all__ = [
    "AirfiConfigFlowHandler",
]
