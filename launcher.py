import os
import sys
import threading
import time
import webview

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

import django
django.setup()

def run_server():
    from django.core.management import call_command
    call_command('runserver', '127.0.0.1:8000', use_reloader=False)

if __name__ == '__main__':
    server_thread = threading.Thread(target=run_server, daemon=True)
    server_thread.start()

    time.sleep(2)

    webview.create_window('ShuttleFlow', 'http://127.0.0.1:8000/', width=1400, height=900)
    webview.start()