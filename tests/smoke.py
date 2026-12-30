"""Run with python3 tests/smoke.py from the extracted folder."""
from concurrent.futures import ThreadPoolExecutor
import http.client, json, re, subprocess, time
server = subprocess.Popen(["bash", "run.sh", "--no-open"], stdout=subprocess.PIPE, text=True)
try:
    host = re.search(r"http://([^/]+)/", server.stdout.readline())[1]
    conn = http.client.HTTPConnection(host, timeout=10)
    conn.request("GET", "/")
    html = conn.getresponse().read().decode()
    key = re.search('data-key="([^"]+)"', html)[1]
    def run(i):
        start = time.monotonic()
        con = http.client.HTTPConnection(host, timeout=10)
        headers = {"Origin": "http://" + host, "X-RT": key if i >= 0 else "invalid"}
        con.request("POST", "/draft", f"Plain\0This damn panel jumps when the image loads. Keep {i} px.\0".encode(), headers)
        resp = con.getresponse()
        data = resp.read()
        if i < 0:
            assert resp.status == 403
        else:
            assert resp.status == 200 and json.loads(data)["body"] == f"This panel jumps when the image loads. Keep {i} px."
        return (time.monotonic() - start)*1000
    run(-1)
    with ThreadPoolExecutor(max_workers=8) as pool:
        times = sorted(pool.map(run, range(500)))
    print(f"500 drafts passed, 8 clients. Local HTTP p50 {times[249]:.2f} ms, p95 {times[474]:.2f} ms. Invalid token rejected.")
finally:
    server.terminate()
    server.wait()
