#!/usr/bin/env python3
"""Запуск: python3 run.py [--check] [--sync-jellyfin]"""

import sys

from jellywatchers.server import main

if __name__ == "__main__":
    sys.exit(main())
