"""Замер НФ-01: python3 load/measure.py http://<стенд>:8000 <id лица>"""
import sys
import time
import urllib.request


def measure(url):
    times = []
    for _ in range(100):
        start = time.perf_counter()
        urllib.request.urlopen(url, timeout=10).read()
        times.append((time.perf_counter() - start) * 1000)
    times.sort()
    print(url)
    print(f"  среднее {sum(times) / 100:.1f} мс, 95 % запросов не дольше {times[94]:.1f} мс")


base = sys.argv[1]
person_id = sys.argv[2]
measure(f"{base}/api/v1/stats/incidents/count?date_from=2024-01-01&date_to=2024-12-31")
measure(f"{base}/api/v1/stats/persons/{person_id}/incidents/count")
