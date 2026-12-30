"""Bounded malformed-request and saturation regression for local Rage Translator only.

Never accepts a network destination from user input; the child announces a 127.0.0.1
port. Logs contain case IDs and statuses, not auth tokens or prompt text.
"""
import argparse
import http.client
import json
from pathlib import Path
import queue
import re
import socket
import subprocess
import threading
import time

def status_of(raw):
    if not raw:return "closed"
    m=re.match(rb"HTTP/1\.[01] ([1-5][0-9]{2}) ",raw)
    return int(m[1]) if m else "invalid"

def denied(status):
    return status=="closed" or type(status) is int and 400<=status<500

def port_from_banner(line):
    m=re.search(r"http://127\.0\.0\.1:(\d{1,5})/",line)
    if not m or not 1<=int(m[1])<=65535:raise ValueError("Expected loopback port.")
    return int(m[1])

def malformed_cases(host,key):
    body=b"Plain\0This damn panel jumps. Keep 27 px.\0"
    h=[f"Host: {host}",f"Origin: http://{host}",f"X-RT: {key}",f"Content-Length: {len(body)}"]
    def req(headers,payload=body,method="POST",path="/draft"):
        return (f"{method} {path} HTTP/1.1\r\n"+"\r\n".join(headers)+"\r\n\r\n").encode()+payload
    return [
        ("wrong_host",req(["Host: invalid.local",*h[1:]])),
        ("missing_host",req(h[1:])),
        ("duplicate_host",req(h+[h[0].lower()])),
        ("duplicate_origin",req(h+[h[1]])),
        ("duplicate_token",req(h+[h[2]])),
        ("duplicate_length",req(h+[h[3]])),
        ("wrong_origin",req([h[0],"Origin: https://invalid.local",*h[2:]])),
        ("wrong_token",req([*h[:2],"X-RT: invalid",h[3]])),
        ("transfer_encoding",req(h+["Transfer-Encoding: chunked"])),
        ("malformed_header",req(h+["invalid header"])),
        ("header_whitespace",req(h+["X RT: invalid"])),
        ("huge_header",req(h+["X-Pad: "+"a"*17000])),
        ("missing_length",req(h[:3])),
        ("huge_length",req(h[:3]+["Content-Length: 1000001"],b"")),
        ("signed_length",req(h[:3]+[f"Content-Length: +{len(body)}"])),
        ("unknown_target",req(h[:3]+["Content-Length: 5"],b"x\0a\0b")),
        ("extra_draft_field",req(h[:3]+["Content-Length: 11"],b"Plain\0a\0b\0c")),
        ("missing_draft_field",req(h[:3]+["Content-Length: 7"],b"Plain\0a")),
        ("truncated_body",req(h,body[:4])),
        ("invalid_utf8",req(h[:3]+["Content-Length: 1"],b"\xff")),
        ("get_with_body",req([h[0],h[3]],body,"GET","/")),
        ("invalid_http_version",req(h).replace(b"HTTP/1.1",b"HTTP/1.0",1)),
    ]

def raw_request(port,request):
    raw=bytearray()
    try:
        with socket.create_connection(("127.0.0.1",port),timeout=6) as conn:
            conn.sendall(request);conn.shutdown(socket.SHUT_WR)
            conn.settimeout(6)
            while len(raw)<4096:
                try:chunk=conn.recv(4096)
                except ConnectionResetError:break
                if not chunk:break
                raw.extend(chunk)
                if b"\r\n\r\n" in raw:break
    except ConnectionResetError:pass
    except (socket.timeout,TimeoutError):return "timeout"
    except OSError:return "transport_error"
    return status_of(bytes(raw))

def request(port,path,body=None,key=None):
    c=http.client.HTTPConnection("127.0.0.1",port,timeout=6)
    try:
        headers={} if body is None else {"Origin":f"http://127.0.0.1:{port}","X-RT":key or ""}
        c.request("GET" if body is None else "POST",path,body,headers)
        r=c.getresponse();return r.status,r.read(65536)
    finally:c.close()

def qualify_port(port):
    status,html=request(port,"/")
    m=re.search(rb'data-key="([0-9a-fA-F]+)"',html)
    if status!=200 or not m:raise RuntimeError("Could not acquire local test session.")
    key=m[1].decode()
    def positive():
        s,b=request(port,"/draft",b"Plain\0This damn panel jumps. Keep 27 px.\0",key)
        return s==200 and "27 px" in json.loads(b)["body"]
    results=[{"id":"positive_before","passed":positive()}]
    for id,raw in malformed_cases(f"127.0.0.1:{port}",key):
        s=raw_request(port,raw);results.append({"id":id,"status":s,"passed":denied(s)})
    # Exactly the documented connection cap, with an intentionally unfinished header.
    # Every connection is closed before recovery is measured.
    sockets=[]
    try:
        for _ in range(24):
            c=socket.create_connection(("127.0.0.1",port),timeout=2)
            sockets.append(c);c.sendall(b"GET / HTTP/1.1\r\n")
        time.sleep(.25)
        s=raw_request(port,(f"GET / HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\n\r\n").encode())
        results.append({"id":"saturation_bound","status":s,"passed":s==503})
    finally:
        for c in sockets:c.close()
    # Allow worker slots to unwind, never wait indefinitely.
    recovered=False
    for _ in range(15):
        try:
            if positive():recovered=True;break
        except (OSError,http.client.HTTPException):pass
        time.sleep(.1)
    results.append({"id":"recovery_after_saturation","passed":recovered})
    return results

def qualify(exe,allow_preview=False):
    proc=subprocess.Popen([str(exe),"--no-open"],cwd=exe.parent,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,encoding="utf-8",errors="replace")
    q=queue.Queue(maxsize=1)
    threading.Thread(target=lambda:q.put(proc.stdout.readline()),daemon=True).start()
    try:
        line=q.get(timeout=15)
        candidate=line.startswith("Rage Translator 0.2-dev  •")
        if not candidate and not allow_preview:raise RuntimeError("Fresh candidate required.")
        results=qualify_port(port_from_banner(line))
        return {"binary":"0.2-dev" if candidate else "legacy preview","candidate":candidate,
                "checks":results,"passed":sum(r["passed"] for r in results),"total":len(results),
                "gate_passed":candidate and all(r["passed"] for r in results)}
    finally:
        proc.kill();proc.wait(timeout=10);proc.stdout.close()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--exe",type=Path,default=Path(__file__).resolve().parents[1]/"bin/rage-translator")
    p.add_argument("--allow-preview",action="store_true")
    p.add_argument("--report",type=Path)
    a=p.parse_args();r=qualify(a.exe.resolve(),a.allow_preview)
    if a.report:a.report.write_text(json.dumps(r,indent=2)+"\n")
    print(json.dumps(r,indent=2))
    return 0 if r["gate_passed"] else 1

if __name__=="__main__":raise SystemExit(main())
