#!/usr/bin/env python3
"""Entry point for running the MCP server"""
from src.main import main
import asyncio

if __name__ == "__main__":
    asyncio.run(main())