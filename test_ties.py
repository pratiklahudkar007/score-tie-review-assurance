import unittest,itertools,random,json
from pathlib import Path
from collections import Counter
from fastapi.testclient import TestClient
from ties import Case,assess,fixture,benchmark,SCENARIOS
from app import app

def c(i,s,y,g="A"):return Case(str(i),s,y,g)
def oracle(rows,k):
    # Enumerate all complete label assignments and all equally ranked legal subsets.
    sets=list(itertools.combinations(rows,k))
    best=max(sum(x.score for x in s) for s in sets)
    feasible=[s for s in sets if sum(x.score for x in s)==best]
    counts=[];segments={}
    for subset in feasible:
        known=sum(x.outcome==1 for x in subset)
        missing=sum(x.outcome is None for x in subset)
        counts.extend(range(known,known+missing+1))
        for seg in {x.segment for x in rows}:
            segments.setdefault(seg,[]).append(sum(x.segment==seg for x in subset))
    return min(counts),max(counts),segments,Counter(sum(x.outcome==1 for x in s) for s in feasible),len(feasible)
class TestCore(unittest.TestCase):
    def sample(self):return [c(1,9,1),c(2,8,0),c(3,8,1,"B"),c(4,8,1,"B"),c(5,1,1)]
    def test_sharp(self):
        x=assess(self.sample(),3,3,True);self.assertEqual((x["capture_lower"],x["capture_upper"]),(2,3))
    def test_sensitive(self):self.assertEqual(assess(self.sample(),3,3,True)["status"],"TIE_OR_LABEL_SENSITIVE")
    def test_robust(self):self.assertEqual(assess(self.sample(),3,2,True)["status"],"ROBUST_TARGET")
    def test_unreachable(self):self.assertEqual(assess([c(1,1,0),c(2,0,1)],1,1,True)["status"],"TARGET_UNREACHABLE")
    def test_inventory(self):self.assertEqual(assess(self.sample(),3,2,False)["status"],"HOLD_INVENTORY")
    def test_cutoff(self):
        x=assess(self.sample(),3,2,True);self.assertEqual((x["cutoff"],x["mandatory"],x["tie_slots"],x["tie_size"]),(8,1,2,3))
    def test_uniform(self):
        x=assess(self.sample(),3,3,True);self.assertAlmostEqual(x["uniform_target_probability"],1/3);self.assertAlmostEqual(x["uniform_expectation"],7/3)
    def test_pmf(self):self.assertAlmostEqual(sum(v["probability"] for v in assess(self.sample(),3,3,True)["distribution"]),1)
    def test_unknown(self):
        x=assess([c(1,9,None),c(2,8,1),c(3,8,None)],2,2,True);self.assertEqual((x["capture_lower"],x["capture_upper"]),(0,2));self.assertIsNone(x["uniform_expectation"])
    def test_below_unknown(self):self.assertEqual(assess([c(1,9,1),c(2,8,None)],1,1,True)["uniform_expectation"],1)
    def test_all_selected(self):self.assertEqual(assess(self.sample(),5,4,True)["capture_lower"],4)
    def test_input_order(self):self.assertEqual(assess(self.sample(),3,3,True),assess(self.sample()[::-1],3,3,True))
    def test_duplicate(self):
        with self.assertRaises(ValueError):assess([c(1,1,1),c(1,2,0)],1,1,True)
    def test_capacity(self):
        for k in [0,6,True,1.5]:
            with self.subTest(k=k),self.assertRaises(ValueError):assess(self.sample(),k,0,True)
    def test_target(self):
        for t in [-1,4,True,1.5]:
            with self.subTest(t=t),self.assertRaises(ValueError):assess(self.sample(),3,t,True)
    def test_label(self):
        for y in [2,True,1.0]:
            with self.subTest(y=y),self.assertRaises(ValueError):assess([c(1,1,y)],1,1,True)
    def test_score(self):
        for s in [-1,10001,True,1.2]:
            with self.subTest(s=s),self.assertRaises(ValueError):assess([c(1,s,1)],1,1,True)
    def test_empty(self):
        with self.assertRaises(ValueError):assess([],1,1,True)
    def test_large(self):
        rows=[c(i,100,1 if i%2==0 else 0) for i in range(3000)]
        x=assess(rows,1500,750,True);self.assertAlmostEqual(sum(y["probability"] for y in x["distribution"]),1);self.assertAlmostEqual(x["uniform_expectation"],750)
    def test_oracle(self):
        rng=random.Random(117)
        for i in range(250):
            n=rng.randrange(2,9);rows=[c(i,rng.randrange(3),rng.choice([0,1,None]),rng.choice(["A","B"])) for i in range(n)];k=rng.randrange(1,n+1)
            x=assess(rows,k,k//2,True);lo,hi,g,p,nsets=oracle(rows,k)
            self.assertEqual((x["capture_lower"],x["capture_upper"]),(lo,hi))
            for r in x["segments"]:self.assertEqual((r["min_reviews"],r["max_reviews"]),(min(g[r["segment"]]),max(g[r["segment"]])))
            if x["distribution"]:
                self.assertEqual(set(p),{r["captured"] for r in x["distribution"]})
                for r in x["distribution"]:self.assertAlmostEqual(r["probability"],p[r["captured"]]/nsets)
    def test_id_shift(self):
        a,k,t,v,_=fixture(10,"coarse_scores");b,*_=fixture(10,"id_shift")
        x=assess(a,k,t,v);y=assess(b,k,t,v)
        for name in ["capture_lower","capture_upper","uniform_expectation","distribution"]:self.assertEqual(x[name],y[name])
    def test_benchmark(self):
        self.assertEqual(benchmark(),json.loads(Path("benchmark.json").read_text()))
class TestAPI(unittest.TestCase):
    def setUp(self):self.client=TestClient(app)
    def sample(self):return self.client.get("/api/sample").json()
    def test_assets(self):
        for p in ["/","/ui.js","/style.css","/api/benchmark","/api/scenarios"]:self.assertEqual(self.client.get(p).status_code,200)
    def test_fixtures(self):
        for s in SCENARIOS:
            b=self.client.get("/api/sample",params={"scenario":s}).json();self.assertEqual(self.client.post("/api/analyze",json=b).status_code,200)
    def test_invalid_scenario(self):self.assertEqual(self.client.get("/api/sample",params={"scenario":"invalid"}).status_code,422)
    def test_strict_type(self):
        b=self.sample();b["cases"][0]["outcome"]=True;self.assertEqual(self.client.post("/api/analyze",json=b).status_code,422)
    def test_duplicate(self):
        b=self.sample();b["cases"][0]["id"]=b["cases"][1]["id"];self.assertEqual(self.client.post("/api/analyze",json=b).status_code,422)
    def test_export(self):
        b=self.sample();b["cases"][0]["id"]="=FORMULA";r=self.client.post("/api/export",json=b);self.assertEqual(r.status_code,200);self.assertIn("'=FORMULA",r.text);self.assertIn("cutoff-evidence.csv",r.headers["content-disposition"]);self.assertEqual(len(r.text.splitlines()),241)
    def test_no_inventory_default(self):
        b=self.sample();del b["inventory_verified"];self.assertEqual(self.client.post("/api/analyze",json=b).status_code,422)
if __name__=="__main__":unittest.main()
