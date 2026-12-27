from trace_literal import trace,CODES
checks=0
def check(value):
    global checks
    assert value;checks+=1
pid=1234
for code in CODES:
    row=f'I/LiteralDiag( {pid}): LD 100 {code}'
    check(trace(row,pid,100,100)==[dict(elapsed_ns=100,category=code)])
    check(trace(row,pid,101,200)==[])
    check(trace(row,pid,1,99)==[])
for raw in ['I/LiteralDiag( 9999): LD 100 epoch_stop_changed','I/LiteralDiag( 1234): LD 100 arbitrary_text',
            'I/LiteralDiag( 1234): LD 100 scope_refused secret','I/LiteralDiag( 1234): LD -1 scope_refused']:
    try:trace(raw,pid,1,100)
    except ValueError:check(True)
    else:check(False)
check(trace('--------- beginning of main',pid,1,100)==[])
check(trace('I/LiteralDiag( 1234): LD 100 scope_refused\nI/LiteralDiag( 1234): LD 99 initial_proof_accepted',pid,1,100)[0]['elapsed_ns']==99)
print('Literal diagnostic trace controls:',checks)
