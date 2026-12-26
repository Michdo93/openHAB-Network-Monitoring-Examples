#!/usr/bin/env python3
"""Die fünf Items mit den meisten Zustandsmeldungen seit dem Start von openHAB."""
import os
import re

import requests

url = os.environ["OPENHAB_URL"].rstrip("/") + "/rest/metrics/prometheus"
text = requests.get(url, timeout=10).text
muster = re.compile(r'^event_count_total\{.*topic="openhab/items/(\w+)/state"\} (\S+)$', re.M)
zaehler = sorted(((float(n), item) for item, n in muster.findall(text)), reverse=True)
for n, item in zaehler[:5]:
    print(f"{n:6.0f}  {item}")
