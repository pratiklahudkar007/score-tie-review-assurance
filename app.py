from pathlib import Path
from fastapi import FastAPI,HTTPException,Query
from fastapi.responses import FileResponse,StreamingResponse
from pydantic import BaseModel,ConfigDict,Field,StrictInt,StrictBool
from dataclasses import asdict
from ties import Case,assess,fixture,SCENARIOS
import json,csv,io
HERE=Path(__file__).resolve().parent
app=FastAPI(title="Cutoff Evidence Desk")
class Row(BaseModel):
    model_config=ConfigDict(extra="forbid")
    id:str
    score:StrictInt
    outcome:StrictInt|None
    segment:str
class Batch(BaseModel):
    model_config=ConfigDict(extra="forbid")
    cases:list[Row]=Field(min_length=1,max_length=5000)
    capacity:StrictInt
    target:StrictInt
    inventory_verified:StrictBool
def run(b):
    try:return assess([Case(**x.model_dump()) for x in b.cases],b.capacity,b.target,b.inventory_verified)
    except ValueError as e:raise HTTPException(422,str(e))
@app.get("/")
def home():return FileResponse(HERE/"index.html")
@app.get("/style.css")
def css():return FileResponse(HERE/"style.css")
@app.get("/ui.js")
def js():return FileResponse(HERE/"ui.js")
@app.get("/api/scenarios")
def scenarios():return SCENARIOS
@app.get("/api/sample")
def sample(seed:int=Query(10,ge=0,le=100000),scenario:str="coarse_scores"):
    try:r,k,t,v,_=fixture(seed,scenario)
    except ValueError as e:raise HTTPException(422,str(e))
    return {"cases":[asdict(x) for x in r],"capacity":k,"target":t,"inventory_verified":v}
@app.get("/api/benchmark")
def bench():return json.loads((HERE/"benchmark.json").read_text())
@app.post("/api/analyze")
def analyze(b:Batch):return run(b)
def safe(s):return "'"+s if s.lstrip().startswith(("=","+","-","@")) or s.startswith(("\t","\r","\n")) else s
@app.post("/api/export")
def export(b:Batch):
    r=run(b);o=io.StringIO();w=csv.writer(o)
    w.writerow(["id","score","observed_outcome","segment","position","id_selected","status"])
    for x in r["rows"]:w.writerow([safe(x["id"]),x["score"],x["outcome"],safe(x["segment"]),x["position"],x["id_selected"],r["status"]])
    return StreamingResponse(iter([o.getvalue()]),media_type="text/csv",headers={"Content-Disposition":'attachment; filename="cutoff-evidence.csv"'})
