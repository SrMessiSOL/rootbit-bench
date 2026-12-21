
from rb.compiler import Compiler
from rb.language import Program
from rb.ir import encode
from rb.client import interface,typed
from rb.profile import analyze
from rb.dev import simulate
from rb.fixture import pack,writable_state
import base64,json
def build(source,fixture,compact,fast,live,paired):
    if len(source.encode())>16384:raise ValueError("Source exceeds 16 KiB")
    metadata={}
    c=Compiler(Program(encode(source,metadata)))
    c.compact_errors=compact
    c.fast_returns=fast
    c.live_alloc=live or paired
    c.paired=paired
    c.adaptive=paired
    c.global_alloc=paired
    c.tuned=paired
    c.precision=paired
    c.compact_wide=paired
    c.fused=paired
    binary,listing=c.build()
    abi=interface(c.p,metadata)
    output=dict(assembly=listing,idl=abi,typescript=typed(abi),profile=analyze(c),
        elf=base64.b64encode(binary).decode())
    if fixture.strip():
        try:
            case=json.loads(fixture)
            output['wire']=[base64.b64encode(x).decode() for x in pack(c.p,case)]
            trace=simulate(c,binary,case,step=True,trace_limit=4096)
            for frame in trace["steps"]:
                frame["registers"]=[str(v) for v in frame["registers"]]
            if trace["status"]==0:
                output["writes"]=[(k,base64.b64encode(b).decode()) for k,b in writable_state(c.p,trace["state"])]
            trace['state']={k:str(v) for k,v in trace['state'].items()}
            output['trace']=trace
        except Exception as e:
            output['caseError']=str(e)
    return json.dumps(output)

for opt in (False,True):
 x=json.loads(build("""program quote
input amount:u64
account state mut owned value:u64
require amount > 0
state.value = muldiv(amount,997,1000)
accept""",json.dumps(dict(inputs=dict(amount=1000),accounts=dict(state=dict(value=0)),status=0)),opt,opt,opt,opt))
 assert x['elf']==json.load(open('quote.json'))['b' if opt else 'a']