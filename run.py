"""
SentinelAI - Main Entry Point
Starts the Flask API backend.
Then run the dashboard separately: streamlit run dashboard/dashboard.py
"""

import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from backend.app import start_server

if __name__ == "__main__":
    # Only this computer can reach the server. To let other devices on the same
    # network in, set SENTINEL_HOST=0.0.0.0 first. There is no password, so only
    # do that on a network you trust.
    start_server(host=os.environ.get("SENTINEL_HOST", "127.0.0.1"), port=5000)
