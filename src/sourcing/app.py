"""Local JSON API and static dashboard; Python standard library only."""
from __future__ import annotations
import json, mimetypes, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from src.sourcing.agents import run_borrower
from src.sourcing.cohort import public_borrower, public_decision, run_cohort
from src.sourcing.policy import search_policy
from src.sourcing.direct_economics import Scenario, compare_sourcing
from src.sourcing.strategy import compare_policy

ROOT=Path(__file__).resolve().parents[2]; WEB=ROOT/"web"; _cache=run_cohort(); _by_id={b.borrower_id:b for b in _cache["borrowers"]}
class Handler(BaseHTTPRequestHandler):
    server_version="SourcingSandbox/0.1"
    def log_message(self, fmt, *args): print(json.dumps({"event":"http","message":fmt%args}))
    def send_json(self, status, payload):
        body=json.dumps(payload,ensure_ascii=False).encode(); self.send_response(status); self.send_header("Content-Type","application/json; charset=utf-8"); self.send_header("Content-Length",str(len(body))); self.send_header("Cache-Control","no-store"); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        parsed=urlparse(self.path); path=parsed.path; q=parse_qs(parsed.query)
        if path=="/api/health": return self.send_json(200,{"ok":True,"mode":"synthetic_demo","borrowers":_cache["count"]})
        if path=="/api/direct-economics": return self.send_json(200,compare_sourcing(Scenario()))
        if path=="/api/summary": return self.send_json(200,{k:v for k,v in _cache.items() if k not in ("borrowers","decision_rows")})
        if path=="/api/borrowers":
            term=q.get("q",[""])[0].lower(); flt=q.get("status",[""])[0]; rows=[]
            for b,d in zip(_cache["borrowers"],_cache["decision_rows"]):
                if term and term not in (b.borrower_id+b.city+b.source+b.scenario_truth).lower(): continue
                if flt=="fraud" and not d.fraud_flags: continue
                if flt=="ready" and not d.vkyc_ready: continue
                rows.append({**public_borrower(b),"final_status":d.final_status,"prequalification":d.prequalification,"risk_band":d.risk_band,"fraud_flags":d.fraud_flags,"outreach_status":d.outreach_status,"vkyc_ready":d.vkyc_ready})
            return self.send_json(200,rows)
        if path.startswith("/api/borrowers/") and path.endswith("/trace"):
            bid=path.split("/")[-2]; b=_by_id.get(bid)
            return self.send_json(404,{"error":"borrower_not_found"}) if b is None else self.send_json(200,{"borrower":public_borrower(b),"decision":public_decision(run_borrower(b))})
        if path=="/api/policy/search": return self.send_json(200,search_policy(q.get("q",[""])[0]))
        if path=="/api/recommendations": return self.send_json(200,_cache["strategy"])
        if path=="/": path="/index.html"
        target=(WEB/path.lstrip("/")).resolve()
        if WEB.resolve() not in target.parents or not target.is_file(): return self.send_json(404,{"error":"not_found"})
        body=target.read_bytes(); self.send_response(200); self.send_header("Content-Type",mimetypes.guess_type(target.name)[0] or "application/octet-stream"); self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_POST(self):
        path=urlparse(self.path).path
        if path not in ("/api/simulate","/api/strategy/compare"): return self.send_json(404,{"error":"not_found"})
        try:
            p=json.loads(self.rfile.read(int(self.headers.get("Content-Length",0)))); foir=float(p.get("foir_limit",.55)); count=int(p.get("count",1000))
            if not .25<=foir<=.8 or not 500<=count<=10000: raise ValueError("foir_limit must be .25-.80 and count 500-10000")
            if path=="/api/strategy/compare": return self.send_json(200,compare_policy(foir,count,int(p.get("seed",20261206))))
            r=run_cohort(count,int(p.get("seed",20261206)),foir)
            return self.send_json(200,{k:v for k,v in r.items() if k not in ("borrowers","decision_rows")})
        except (ValueError,TypeError,json.JSONDecodeError) as e: return self.send_json(400,{"error":"invalid_input","detail":str(e)})
def main():
    host=os.environ.get("HOST","127.0.0.1"); port=int(os.environ.get("PORT","8765")); print(f"Dashboard http://{host}:{port}")
    ThreadingHTTPServer((host,port),Handler).serve_forever()
if __name__=="__main__": main()
