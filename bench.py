"""Rootbit Bench preview. One instruction, independent simulations, local only."""
import argparse, json, hashlib, math, statistics, html, sys
from pathlib import Path

def sha(b):
    return hashlib.sha256(b).hexdigest()

def inspect(b):
    if len(b)<64 or b[:6]!=b'\x7fELF\x02\x01' or int.from_bytes(b[18:20],'little') not in (247,263):
        raise ValueError('expected a Solana ELF64 file')
    return dict(bytes=len(b), sha256=sha(b))

def execute(binary, fixture):
    from solders.litesvm import LiteSVM
    from solders.pubkey import Pubkey
    from solders.account import Account
    from solders.keypair import Keypair
    from solders.instruction import Instruction, AccountMeta
    from solders.transaction import Transaction
    from solders.transaction_metadata import FailedTransactionMetadata
    pk=Pubkey.from_string
    program=pk(fixture['program']) if 'program' in fixture else Pubkey(bytes([73])*32)
    payer=Keypair.from_seed(bytes([42])*32) # local throwaway only
    vm=LiteSVM()
    vm.set_account(payer.pubkey(),Account(1000000000,b'',Pubkey.default()))
    vm.add_program(program,binary)
    for a in fixture.get('accounts',[]):
        vm.set_account(pk(a['address']),Account(a['lamports'],bytes.fromhex(a['hex']),pk(a['owner'])))
    rows=[]
    for c in fixture['cases']:
        metas=[AccountMeta(pk(m['address']),False,m['writable']) for m in c.get('keys',[])]
        if c.get('payerSigner'):
            metas.append(AccountMeta(payer.pubkey(),True,False))
        data=bytes.fromhex(c['hex']) if 'hex' in c else c['text'].encode()
        ix=Instruction(program,data,metas)
        tx=Transaction.new_signed_with_payer([ix],payer.pubkey(),[payer],vm.latest_blockhash())
        if len(bytes(tx))>1232:
            raise ValueError('transaction too large')
        result=vm.simulate_transaction(tx)
        meta=result.meta()
        failed=isinstance(result,FailedTransactionMetadata)
        state={} if failed else {str(k):sha(bytes(a)) for k,a in result.post_accounts() if k!=program}
        rows.append(dict(cu=meta.compute_units_consumed(),error=str(result.err()) if failed else None,
            state=state,returned=meta.return_data().to_json(),logs=meta.logs()))
    return rows

def stats(xs):
    xs=sorted(xs)
    return dict(mean=statistics.mean(xs),maximum=max(xs),**{'p'+str(q):xs[math.ceil(len(xs)*q/100)-1] for q in (50,95,99)})

def compare(cases,left,right,tolerance):
    if not cases or not math.isfinite(tolerance) or tolerance<0:
        raise ValueError('invalid cases or tolerance')
    groups={}
    rows=[]
    for c,a,b in zip(cases,left,right,strict=True):
        diff=[k for k in ('error','state','returned') if a[k]!=b[k]]
        rows.append(dict(case=c['name'],before=a,after=b,differences=diff))
        g=groups.setdefault(c['group'],[[],[]])
        if a['error'] is None and b['error'] is None:
            g[0].append(a['cu'])
            g[1].append(b['cu'])
    summary={}
    for name,(x,y) in groups.items():
        if not x:
            raise ValueError('no paired successes in '+name)
        a,b=stats(x),stats(y)
        summary[name]=dict(n=len(x),before=a,after=b,regression=100*(b['p95']-a['p95'])>tolerance*a['p95'])
    failed=any(r['differences'] or r['before']['error'] or r['after']['error'] for r in rows) or any(s['regression'] for s in summary.values())
    def messages(row):
        return [x for x in row.get('logs',[]) if x.startswith('Program log:')]
    changed=sum(messages(a)!=messages(b) for a,b in zip(left,right))
    return dict(programLogChanges=changed,failed=failed,groups=summary,rows=rows,tolerancePct=tolerance)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('action',choices=['compare','inspect'])
    for key in ['before','after','fixtures']:
        ap.add_argument('--'+key,type=Path,required=True)
    ap.add_argument('--limit',type=float,default=0.0)
    ap.add_argument('--out',default='report')
    args=ap.parse_args()
    x,y,f=[p.read_bytes() for p in (args.before,args.after,args.fixtures)]
    fixture=json.loads(f)
    report=dict(mode=args.action,before=inspect(x),after=inspect(y),fixtureHash=sha(f),cases=len(fixture['cases']))
    if args.action=='compare':
        from importlib.metadata import version
        report['solders']=version('solders')
        report.update(compare(fixture['cases'],execute(x,fixture),execute(y,fixture),args.limit))
    Path(args.out+'.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    report.pop('rows',None)
    body=json.dumps(report,indent=2)
    print(body)
    Path(args.out+'.html').write_text('<meta charset=utf-8><title>Rootbit Bench</title><style>body{background:#101622;color:#def;font:16px monospace;margin:5%}h1{color:#70ebce}pre{white-space:pre-wrap;overflow-wrap:anywhere}</style><h1>Rootbit Bench / '+args.action+'</h1><pre>'+html.escape(body)+'</pre>',encoding='utf8')
    return int(report.get('failed',False))

if __name__=='__main__':
    try:
        sys.exit(main())
    except Exception as e:
        print('Incomplete run:',e,file=sys.stderr)
        sys.exit(2)
