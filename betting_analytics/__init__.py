"""
Betting Analytics Stack
Advanced betting analytics with +EV detection, correlation analysis, and live monitoring.
"""

__version__ = '1.0.0'

from .api import OddsAPIClient, OddsCache
from .calculators import EVCalculator, HedgeCalculator, OddsData, EVResult, HedgeOpportunity
from .models import CorrelationAnalyzer, ParlayBuilder, ParlayLeg, Parlay, CorrelationResult
from .utils import LiveOddsMonitor, OddsMovement, Alert, console_alert_handler
from .config import config

__all__ = [
    # API
    'OddsAPIClient',
    'OddsCache',

    # Calculators
    'EVCalculator',
    'HedgeCalculator',
    'OddsData',
    'EVResult',
    'HedgeOpportunity',

    # Models
    'CorrelationAnalyzer',
    'ParlayBuilder',
    'ParlayLeg',
    'Parlay',
    'CorrelationResult',

    # Utils
    'LiveOddsMonitor',
    'OddsMovement',
    'Alert',
    'console_alert_handler',

    # Config
    'config'
]
