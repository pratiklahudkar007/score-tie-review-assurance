"""Historical forensic review evaluation: exact cutoff tie sensitivity."""
from dataclasses import dataclass,asdict
from math import comb
import random,json
from collections import Counter

@dataclass(frozen=True)
class Case:
    id:str
    score:int
    outcome:int|None
    segment:str

def assess(cases:list[Case],k:int,target:int,inventory_verified:bool):
    n=len(cases)
    if not 1<=n<=5000 or type(k)!=int or not 1<=k<=n or type(target)!=int or not 0<=target<=k or type(inventory_verified)!=bool:
        raise ValueError("Require 1–5000 cases, 1 ≤ capacity ≤ case count, and 0 ≤ target ≤ capacity")
    for c in cases:
        if not isinstance(c.id,str) or not c.id.strip() or len(c.id)>80 or not isinstance(c.segment,str) or not c.segment.strip() or len(c.segment)>60 or type(c.score)!=int or not 0<=c.score<=10000 or c.outcome not in (None,0,1) or (c.outcome is not None and type(c.outcome)!=int):
            raise ValueError("Invalid case ID, score, binary outcome or segment")
    if len({c.id for c in cases})!=n:raise ValueError("Case IDs must be unique")
    ranked=sorted(cases,key=lambda c:(-c.score,c.id))
    cut=ranked[k-1].score
    above=[c for c in ranked if c.score>cut]; tied=[c for c in ranked if c.score==cut]
    r=k-len(above); m=len(tied)
    a=sum(c.outcome==1 for c in above);au=sum(c.outcome is None for c in above)
    p=sum(c.outcome==1 for c in tied);u=sum(c.outcome is None for c in tied)
    lo=a+max(0,r-(m-p));hi=a+au+min(r,p+u)
    chosen=ranked[:k];observed=sum(c.outcome==1 for c in chosen);unknown=sum(c.outcome is None for c in chosen)
    exact=not any(c.outcome is None for c in above+tied)
    pmf=[]
    if exact:
        den=comb(m,r)
        pmf=[{"captured":a+x,"probability":comb(p,x)*comb(m-p,r-x)/den} for x in range(max(0,r-(m-p)),min(p,r)+1)]
    segments=[]
    for s in sorted({c.segment for c in cases}):
        x=sum(c.segment==s for c in above);y=sum(c.segment==s for c in tied)
        segments.append({"segment":s,"min_reviews":x+max(0,r-(m-y)),"max_reviews":x+min(r,y),"id_reviews":sum(c.segment==s for c in chosen),"uniform_expected":x+r*y/m})
    status="HOLD_INVENTORY" if not inventory_verified else ("ROBUST_TARGET" if lo>=target else "TARGET_UNREACHABLE" if hi<target else "TIE_OR_LABEL_SENSITIVE")
    return {"status":status,"n":n,"capacity":k,"target":target,"cutoff":cut,"mandatory":len(above),"tie_size":m,"tie_slots":r,"capture_lower":lo,"capture_upper":hi,"id_lower":observed,"id_upper":observed+unknown,"uniform_expectation":a+r*p/m if exact else None,"uniform_target_probability":sum(x["probability"] for x in pmf if x["captured"]>=target) if exact else None,"distribution":pmf,"segments":segments,"rows":[dict(asdict(c),position="mandatory" if c.score>cut else "boundary" if c.score==cut else "below",id_selected=i<k) for i,c in enumerate(ranked)],"inventory_verified":inventory_verified,"missing_boundary_outcomes":au+u}

SCENARIOS=("fine_scores","coarse_scores","id_shift","missing_outcomes","unknown_inventory","hidden_omission")
def fixture(seed:int,scenario:str):
    if scenario not in SCENARIOS:raise ValueError("Unknown fixture")
    rng=random.Random(seed)
    latent=[]
    for i in range(240):
        segment="A" if i<120 else "B"
        raw=rng.randrange(10000)
        # Same underlying risk rank; shifted segment outcome mechanism.
        y=int(rng.random()<(.08+.68*(raw/10000)**2+(0.12 if segment=="B" else 0)))
        latent.append((i,segment,raw,y))
    rows=[]
    for i,s,raw,y in latent:
        score=raw if scenario=="fine_scores" else raw//2500*2500
        ident=f"C{i:03d}" if scenario!="id_shift" else f"C{239-i:03d}"
        outcome=None if scenario=="missing_outcomes" and (i%3==0) else y
        if scenario=="hidden_omission" and raw>=7500 and y==1 and i%2==0:continue
        rows.append(Case(ident,score,outcome,s))
    truth=[Case(f"C{i:03d}",raw if scenario=="fine_scores" else raw//2500*2500,y,s) for i,s,raw,y in latent]
    return rows,48,31,scenario!="unknown_inventory",truth

def benchmark(seeds=180):
    result={}
    for s in SCENARIOS:
        counts=Counter(); widths=[]; expected=[]
        for i in range(seeds):
            rows,k,target,inventory,truth=fixture(i,s)
            out=assess(rows,k,target,inventory); actual=assess(truth,k,target,True)
            counts[out["status"]]+=1
            counts["id_meets"]+=out["id_lower"]>=target
            counts["id_meets_but_not_robust"]+=out["id_lower"]>=target and actual["capture_lower"]<target
            counts["bounds_cover_true_range"]+=out["capture_lower"]<=actual["capture_lower"] and out["capture_upper"]>=actual["capture_upper"]
            counts["false_robust"]+=out["status"]=="ROBUST_TARGET" and actual["capture_lower"]<target
            counts["false_unreachable"]+=out["status"]=="TARGET_UNREACHABLE" and actual["capture_upper"]>=target
            widths.append(out["capture_upper"]-out["capture_lower"])
            if out["uniform_expectation"] is not None:expected.append(out["uniform_expectation"])
        result[s]={**dict(counts),"mean_width":sum(widths)/seeds,"mean_uniform":sum(expected)/len(expected) if expected else None}
    return {"seeds":seeds,"scenarios":result,"base_cases":240,"capacity":48,"target":31}
if __name__=="__main__":print(json.dumps(benchmark(),indent=2,sort_keys=True))
