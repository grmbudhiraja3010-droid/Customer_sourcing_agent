"""Minimal MCP-compatible stdio JSON-RPC server exposing safe synthetic tools."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.sourcing.agents import _aa_cashflow, _gst_check
from src.sourcing.domain import ConsentError
from src.sourcing.cohort import run_cohort
from src.sourcing.policy import search_policy

TOOLS=[{"name":"cohort_summary","description":"Return aggregate metrics from the synthetic cohort.","inputSchema":{"type":"object","properties":{},"additionalProperties":False}},
 {"name":"borrower_trace","description":"Run agent trace for a synthetic borrower ID.","inputSchema":{"type":"object","properties":{"borrower_id":{"type":"string"}},"required":["borrower_id"],"additionalProperties":False}},
 {"name":"mock_aa_cashflow","description":"Consent-gated synthetic AA cash-flow data. Refuses when the demo consent artefact is absent.","inputSchema":{"type":"object","properties":{"borrower_id":{"type":"string"}},"required":["borrower_id"],"additionalProperties":False}},
 {"name":"mock_gst_lookup","description":"Consent-gated synthetic GST risk signal. No real GSTN connection.","inputSchema":{"type":"object","properties":{"borrower_id":{"type":"string"}},"required":["borrower_id"],"additionalProperties":False}},
 {"name":"mock_bureau_check","description":"Consent-gated synthetic bureau fields. No real bureau connection.","inputSchema":{"type":"object","properties":{"borrower_id":{"type":"string"}},"required":["borrower_id"],"additionalProperties":False}},
 {"name":"whatsapp_preview","description":"Preview or suppress a synthetic outreach message; never sends a message.","inputSchema":{"type":"object","properties":{"borrower_id":{"type":"string"}},"required":["borrower_id"],"additionalProperties":False}},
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
        elif name in ("borrower_trace","mock_aa_cashflow","mock_gst_lookup","mock_bureau_check","whatsapp_preview"):
            item=_rows.get(args.get("borrower_id"))
            if item is None: value={"error":"borrower_not_found"}
            else:
                b,d=item
                try:
                    if name=="borrower_trace": value={"borrower":b.to_public_dict(),"decision":d.to_dict()}
                    elif name=="mock_aa_cashflow": value={"data":_aa_cashflow(b),"synthetic":True,"provider":"mock_aa"}
                    elif name=="mock_gst_lookup": value={"data":_gst_check(b),"synthetic":True,"provider":"mock_gstn"}
                    elif name=="mock_bureau_check":
                        if not b.bureau_consent: raise ConsentError("BUREAU_CONSENT_REQUIRED")
                        value={"bureau_score":b.bureau_score,"recent_dpd_30":b.recent_dpd_30,"synthetic":True,"provider":"mock_bureau"}
                    elif b.dnd_registered or not b.marketing_consent: value={"status":"suppressed","sent":False,"reason":"DND_OR_MARKETING_CONSENT"}
                    else: value={"status":"preview_only","sent":False,"language":b.preferred_language,"text":d.outreach_draft}
                except ConsentError as exc: value={"error":str(exc),"provider":"mock_sandbox"}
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
