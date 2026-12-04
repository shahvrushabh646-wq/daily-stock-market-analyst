import os,requests
from run_scanner import run
from io import StringIO
import contextlib

TOKEN=os.getenv("TELEGRAM_TOKEN")
CHAT=os.getenv("TELEGRAM_CHAT_ID")

def send(msg):
    if not TOKEN or not CHAT:
        print("Telegram not configured");return
    url=f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    requests.post(url,data={"chat_id":CHAT,"text":msg[:4000]})

def main():
    buf=StringIO()
    with contextlib.redirect_stdout(buf):run()
    send(buf.getvalue())

if __name__=="__main__":main()
