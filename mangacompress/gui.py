# -*- coding: utf-8 -*-
"""Compatibility shim: the PyQt5 implementation lives in mangacompress.ui."""

from .ui.app import App, launch

__all__ = ["App", "launch"]
