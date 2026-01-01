"""
Trade Libraries - Chunked Modular Structure
============================================
VERIFIED FIELD STANDARDS BY USA CONSTRUCTION INC.
Serving America Since 1986 - 40 Years of Industry Experience

This package provides modular, dynamically-loaded trade libraries
for construction material takeoffs.
"""

from .trade_loader import TradeLibraryLoader, get_loader

__all__ = ['TradeLibraryLoader', 'get_loader']
