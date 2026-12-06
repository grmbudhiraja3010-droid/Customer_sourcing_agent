"""Minimal MCP-compatible stdio JSON-RPC server exposing safe synthetic tools."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.sourcing.cohort import run_cohort
from src.sourcing.policy import search_policy

TOOLS=[{"name":"cohort_summary","description":"Return aggregate metrics from the synthetic cohort.","inputSchema":{"type":"object","properties":{},"additionalProperties":False}},
 {"name":"borrower_trace","description":"Run agent trace for a synthetic borrower ID.","inputSchema":{"type":"object","properties":{"borrower_id":{"type":"string"}},"required":["borrower_id"],"additionalProperties":False}},
 {"name":"policy_search","description":"Search summarized public policy passages with source citations.","inputSchema":{"type":"object","properties":{"query":{"type":"string"}},"required":["query"],"additionalProperties":False}}]
_cohort=run_cohort(); _rows={b.borrower_id:(b,d) for b,d in zip(_cohort["borrowers"],_cohort["decision_rows"])}
def reply(msg):
    method=msg.get("method"); params=msg.get("params",{}); rid=msg.get("id")
    if method=="notifications/initialized": return None
    if method=="initialize": result={"protocolVersion":params.get("protocolVersion","2024-11-05"),"capabilities":{"tools":{"listChanged":False}},"serverInfo":{"name":"customer-sourcing-sandbox","version":"0.1.0"}}
    elif method=="ping": result={}
    elif method=="tools/list": result={"tools":TOOLS}
    elif method=="tools/call":
        name=params.get("name"); args=params.get("arguments",{})
        if name=="cohort_summary": value={k:v for k,v in _cohort.items() if k not in ("borrowers","decision_rows")}
        elif name=="policy_search": value=search_policy(args.get("query",""))
        elif name=="borrower_trace":
            item=_rows.get(args.get("borrower_id"))
            value={"error":"borrower_not_found"} if item is None else {"borrower":item[0].to_public_dict(),"decision":item[1].to_dict()}
        else: value={"error":"unknown_tool"}
        result={"content":[{"type":"text","text":json.dumps(value,ensure_ascii=False)}],"isError":isinstance(value,dict) and "error" in value}
    else: return {"jsonrpc":"2.0","id":rid,"error":{"code":-32601,"message":"Method not found"}}
    return {"jsonrpc":"2.0","id":rid,"result":result}
def main():
    for line in sys.stdin:
        try:
            message=json.loads(line); response=reply(message)
            if response is not None: sys.stdout.write(json.dumps(response,ensure_ascii=False)+"\n"); sys.stdout.flush()
        except Exception as exc:
            sys.stdout.write(json.dumps({"jsonrpc":"2.0","id":None,"error":{"code":-32603,"message":str(exc)}})+"\n"); sys.stdout.flush()
if __name__=="__main__": main()
