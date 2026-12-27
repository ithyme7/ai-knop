from trace_literal import trace,CODES,confirmed_replacement
checks=0
def check(value):
    global checks
    assert value;checks+=1
pid=1234
for code in CODES:
    row=f'I/LiteralRecoveryDiag( {pid}): LR 100 {code}'
    check(trace(row,pid,100,100)==[dict(elapsed_ns=100,category=code)])
    check(trace(row,pid,101,200)==[])
    check(trace(row,pid,1,99)==[])
for raw in ['I/LiteralRecoveryDiag( 9999): LR 100 replacement_scheduled','I/LiteralRecoveryDiag( 1234): LR 100 arbitrary_text',
            'I/LiteralRecoveryDiag( 1234): LR 100 replacement_scheduled secret','I/LiteralRecoveryDiag( 1234): LR -1 replacement_scheduled']:
    try:trace(raw,pid,1,100)
    except ValueError:check(True)
    else:check(False)
check(trace('--------- beginning of main',pid,1,100)==[])
names=('replacement_scheduled','replacement_resumed','terminal_verified_after_replacement')
events=[dict(elapsed_ns=100+i,category=code) for i,code in enumerate(names)]
check(confirmed_replacement(events))
for i in range(3):
    check(not confirmed_replacement(events[:i]+events[i+1:]))
    check(not confirmed_replacement(events+[events[i]]))
for code in ('replacement_stale','replacement_root_refused','replacement_ticket_refused','replacement_refresh_cancelled','replacement_cancelled'):
    check(not confirmed_replacement(events+[dict(elapsed_ns=101,category=code)]))
check(not confirmed_replacement([dict(elapsed_ns=100-i,category=code) for i,code in enumerate(names)]))
check(not confirmed_replacement([dict(elapsed_ns=100,category=code) for code in names]))
print('Literal replacement diagnostic trace controls:',checks)
