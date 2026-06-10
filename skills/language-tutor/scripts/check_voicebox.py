import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import voicebox_api

if voicebox_api.is_voicebox_available():
    print("AVAILABLE")
else:
    voicebox_api.print_connection_error()
    print("UNAVAILABLE")
