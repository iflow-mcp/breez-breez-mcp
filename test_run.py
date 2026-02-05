#!/usr/bin/env python3
import sys
import os

# Add the project directory to sys.path
sys.path.insert(0, os.path.dirname(__file__))

# Set test mode
os.environ['BREEZ_TEST_MODE'] = 'true'

# Import and run
from src.main import main
import asyncio
asyncio.run(main())