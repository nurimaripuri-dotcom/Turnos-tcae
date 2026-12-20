# Busca un rotatorio TCE 3C (15 lineas) con las mismas reglas de la propuesta 9 y
# maximiza las coincidencias entre lineas a 3 de distancia (p. ej. linea 4 y 7).
import sys, os, time
from ortools.sat.python import cp_model
W,D=15,7;n=W*D;T=["M","T","N","/","L"]
cov={d:{"M":4,"T":3,"N":2 if d<5 else 1} for d in range(D)}
m=cp_model.CpModel()
x={(i,t):m.NewBoolVar(f"x{i}{t}") for i in range(n) for t in T}
X=lambda i,t:x[(i%n,t)]
for i in range(n): m.AddExactlyOne([x[(i,t)] for t in T])
for d in range(D):
    for t in "MTN": m.Add(sum(x[(w*D+d,t)] for w in range(W))==cov[d][t])
work={}
for i in range(n):
    v=m.NewBoolVar(f"w{i}");m.Add(v==x[(i,"M")]+x[(i,"T")]+x[(i,"N")]);work[i]=v
Wk=lambda i:work[i%n]
for i in range(n):
    m.Add(X(i+1,"/")==X(i,"N"))
    m.AddImplication(X(i,"/"),X(i+1,"L"));m.AddImplication(X(i,"/"),X(i+2,"L"))
    m.AddBoolOr([X(i,"T").Not(),X(i+1,"M").Not()])
    m.Add(sum(Wk(i+k) for k in range(6))<=5)
    m.Add(sum(X(i+k,"M") for k in range(4))<=3)
    m.Add(sum(X(i+k,"T") for k in range(4))<=3)
    # night preceded by work (M/T)
    m.AddImplication(X(i,"N"),X(i-1,"T"))
    # nights spacing >=6
    m.Add(sum(X(i+k,"N") for k in range(6))<=1)
    # no lone M/T between rests (L or /)
    rest=lambda j:[X(j,"L"),X(j,"/")]
    for t in "MT":
        # forbid rest(i-1) & t(i) & rest(i+1): rest = not work
        m.AddBoolOr([Wk(i-1),X(i,t).Not(),Wk(i+1)])
# soft
m3=[];t3=[];sg=[];r5=[]
for i in range(n):
    a=m.NewBoolVar("");m.Add(a>=X(i,"M")+X(i+1,"M")+X(i+2,"M")-2);m3.append(a)
    b=m.NewBoolVar("");m.Add(b>=X(i,"T")+X(i+1,"T")+X(i+2,"T")-2);t3.append(b)
    c=m.NewBoolVar("");m.Add(c>=Wk(i-1)+X(i,"L")+Wk(i+1)-2);sg.append(c)
    e=m.NewBoolVar("");m.Add(e>=sum(Wk(i+k) for k in range(5))-4);r5.append(e)
A=[];AB=[]
for w in range(W):
    V,S,Do=w*D+4,w*D+5,w*D+6
    a=m.NewBoolVar(f"A{w}");m.AddBoolAnd([X(V,"L"),X(S,"L"),X(Do,"L")]).OnlyEnforceIf(a);A.append(a)
    b=m.NewBoolVar(f"B{w}");m.AddBoolAnd([X(V,"/"),X(S,"L"),X(Do,"L")]).OnlyEnforceIf(b)
    ab=m.NewBoolVar(f"AB{w}");m.AddBoolOr([a,b]).OnlyEnforceIf(ab);m.AddImplication(a,ab);m.AddImplication(b,ab);AB.append(ab)
for w in range(W): m.Add(sum(AB[(w+k)%W] for k in range(4))>=1)
MAXM3=int(sys.argv[1]) if len(sys.argv)>1 else 99
m.Add(sum(m3)<=MAXM3);m.Add(sum(sg)<=(int(sys.argv[3]) if len(sys.argv)>3 else 99))
pass
co=[]
for p in range(n):
    for t in "MTN":
        e=m.NewBoolVar("");m.AddImplication(e,X(p,t));m.AddImplication(e,X(p+21,t));co.append(e)
m.Add(sum(t3)<=1);m.Maximize(sum(co))
H=[l.split() for l in open(os.path.join(os.path.dirname(__file__),'inicio.txt')).read().strip().split('\n')]
for w in range(W):
    for d in range(D):
        for t in T: m.AddHint(x[(w*D+d,t)],1 if H[w][d]==t else 0)
OUT=os.environ.get('OUT','resultado.txt')
def grid(v):
    return "\n".join(" ".join(next(t for t in T if v.Value(x[(w*D+d,t)])) for d in range(D)) for w in range(W))
class CB(cp_model.CpSolverSolutionCallback):
    def __init__(s):
        super().__init__();s.t0=time.time()
    def on_solution_callback(s):
        txt=f"coincidencias a 3 lineas: {int(s.ObjectiveValue())} (cota {int(s.BestObjectiveBound())}) a los {int(time.time()-s.t0)} s\n"+grid(s)+"\n"
        print(txt,flush=True);open(OUT,'w').write(txt)
sv=cp_model.CpSolver();sv.parameters.max_time_in_seconds=float(sys.argv[2]) if len(sys.argv)>2 else 200;sv.parameters.num_workers=int(os.environ.get('WORKERS','4'));sv.parameters.log_search_progress=False
st=sv.Solve(m,CB());print(sv.StatusName(st),'objetivo',sv.ObjectiveValue(),'cota',sv.BestObjectiveBound())
if st in (cp_model.OPTIMAL,cp_model.FEASIBLE):
    g=[[next(t for t in T if sv.Value(x[(w*D+d,t)])) for d in range(D)] for w in range(W)]
    print("coinc vecina",sum(sv.Value(v) for v in co),"m3",sum(sv.Value(v) for v in m3),"single",sum(sv.Value(v) for v in sg),"t3",sum(sv.Value(v) for v in t3),"r5",sum(sv.Value(v) for v in r5),"A",sum(sv.Value(v) for v in A),"AB",[w+1 for w in range(W) if sv.Value(AB[w])])
    for r in g: print(" ".join(r))
    open(OUT,'a').write(f"\nFINAL {sv.StatusName(st)} objetivo {sv.ObjectiveValue()} cota {sv.BestObjectiveBound()}\n")
