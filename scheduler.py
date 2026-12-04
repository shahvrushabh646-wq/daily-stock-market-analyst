import time
from run_scanner import run
while True:
    try:run()
    except Exception as e:print("Scheduler error:",e)
    time.sleep(86400)
