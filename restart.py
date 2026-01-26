import os
import subprocess
import time
import random




pkilmpv = subprocess.Popen(["pkill", "-f", "mpv --geometry"])
# pkilvlc = subprocess.Popen(["pkill", "-f", "vlc"])
#time.sleep(0.5)
#pkilmpv.terminate()
pkilpy = subprocess.Popen(["pkill","-f", "loopbinnenv.py"])
time.sleep(1)
#pkilpy.terminate()

pkilchr = subprocess.Popen(["pkill","-f", "chromium"])

#time.sleep(1)
#pkilchr.terminate()
#time.sleep(1)
subprocess.Popen(["python3", "/home/heopd/projects/binnenv/loopbinnenv.py"])
