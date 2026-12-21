"""Independent transaction fixtures for the standard programs bundled with LiteSVM."""
import json, struct
from pathlib import Path
from solders.litesvm import LiteSVM
from solders.pubkey import Pubkey as P
from solders.account import Account
from solders.keypair import Keypair
from solders.instruction import Instruction,AccountMeta
from solders.transaction import Transaction
from solders.transaction_metadata import FailedTransactionMetadata
from bench import stats,execute

payer=Keypair.from_seed(bytes([42])*32)
owner=payer.pubkey()
token=P.from_string('TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA')
extended=P.from_string('TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb')
ata=P.from_string('ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL')
alt=P.from_string('AddressLookupTab1e1111111111111111111111111')
def key(i): return P(bytes([i])*32)
def u(n): return struct.pack('<Q',n)
def meta(k,w=False): return AccountMeta(k,k==owner,w)
def account(k,data,program):
    vm.set_account(k,Account(100000000,data,program))
def measure(pid,data,keys):
    ix=Instruction(pid,data,keys)
    tx=Transaction.new_signed_with_payer([ix],owner,[payer],vm.latest_blockhash())
    result=vm.simulate_transaction(tx)
    if isinstance(result,FailedTransactionMetadata):
        raise RuntimeError((str(pid),result.err(),result.meta().logs()))
    return result.meta().compute_units_consumed()

def run():
    global vm
    vm=LiteSVM()
    account(owner,b'',P.default())
    out={}
    for name,pid in [('SPL Token',token),('Token-2022',extended),('Associated Token Account',ata),('Address Lookup Table',alt)]:
        values=[]
        for i in range(1,33):
            mint=key(i+60)
            if pid==alt:
                table=key(i+100)
                account(table,struct.pack('<IQQBB',1,2**64-1,0,0,1)+bytes(owner)+bytes(2)+bytes(key(45)),alt)
                cu=measure(alt,struct.pack('<IQ',2,i)+bytes(mint)*i,[meta(table,True),meta(owner)])
            else:
                program=token if pid==ata else pid
                account(mint,bytes(36)+u(1000000)+bytes([6,1])+bytes(36),program)
                if pid==ata:
                    wallet=key(i+110)
                    address=P.find_program_address([bytes(wallet),bytes(token),bytes(mint)],ata)[0]
                    cu=measure(ata,bytes([0]),[meta(owner,True),meta(address,True),meta(wallet),meta(mint),meta(P.default()),meta(token)])
                else:
                    for k,n in [(key(50),1000000),(key(51),0)]:
                        account(k,bytes(mint)+bytes(owner)+u(n)+bytes(36)+bytes([1])+bytes(56),pid)
                    cu=measure(pid,bytes([12])+u(i)+bytes([6]),[meta(key(50),True),meta(mint),meta(key(51),True),meta(owner)])
            values.append(cu)
        out[name]=dict(n=len(values),**stats(values))
        print(name,out[name],flush=True)
    return out

report=json.loads(Path('report.json').read_bytes())
fixture=json.loads(Path('memo.json').read_bytes())
for side,v in [('before',1),('after',4)]:
    repeat=execute(Path(f'memo{v}.so').read_bytes(),fixture)
    assert repeat==[r[side] for r in report['rows']]
    logs=[[line for line in row['logs'] if line.startswith('Program log:')] for row in repeat]
    print(side,'payload logged',sum(c['text'] in '\n'.join(lines) for c,lines in zip(fixture['cases'],logs)),'first',str(logs[0])[:100])
    if side=='before': previous=logs
    else: print('log differences',sum(a!=b for a,b in zip(previous,logs)))
print('Memo repeated exactly')
first=run()
assert first==run()
Path('report-suite.json').write_text(json.dumps(first,indent=2))
