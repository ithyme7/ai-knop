#!/usr/bin/env python3
"""Offline signed-APK inventory check for a separately authorized fixture pilot.
No device access, install, signing, network, extraction or source attestation.
Checks immutable temporary snapshots, not a future installed APK.
"""
import argparse,hashlib,hmac,json,os,re,stat,subprocess,tempfile
from pathlib import Path
from mutate import valid_pin
MAX_APK=256*1024*1024
BASELINE_APP=('nl.lokaal.aiknop','66','10.6')
ATLAS=('nl.routeproef.atlas','1','1.0')
def require(test,why):
    if not test:raise ValueError(why)
def snapshot(path,destination,expected):
    require(valid_pin(expected),'invalid expected artifact digest')
    # No symlink, nonregular input or excessive size. Exact expected hash
    # binds the checked snapshot even if the source path changes later.
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    h=hashlib.sha256();size=0
    try:
        info=os.fstat(fd)
        require(stat.S_ISREG(info.st_mode) and 0<info.st_size<=MAX_APK,'invalid APK input')
        with destination.open('xb') as out:
            while True:
                data=os.read(fd,1024*1024)
                if not data:break
                size+=len(data);require(size<=MAX_APK,'APK size limit exceeded')
                h.update(data);out.write(data)
        require(size==info.st_size and hmac.compare_digest(h.hexdigest(),expected),'artifact digest mismatch')
    finally:
        os.close(fd)
    return size
def signer_from(output,expected):
    require(valid_pin(expected),'invalid study signer digest')
    counts=re.findall(r'^Number of signers: ([0-9]+)$',output,re.M)
    signers=re.findall(r'^Signer #([0-9]+) certificate SHA-256 digest: ([0-9a-f]{64})$',output,re.M)
    strong=re.findall(r'^Verified using v[23](?:[.]1)? scheme \(APK Signature Scheme v[23](?:[.]1)?\): (true|false)$',output,re.M)
    require(counts==['1'] and len(signers)==1 and signers[0][0]=='1' and
            'true' in strong and hmac.compare_digest(signers[0][1],expected),
            'single exact study signer and modern verified APK signature required')
def badging_from(output,expected):
    tags=re.findall(r"^package: name='([^']+)' versionCode='([^']+)' versionName='([^']+)'(?: .*)?$",output,re.M)
    require(tags==[expected],'unexpected APK package or version')
def permission_lines(output,package):
    lines=output.splitlines()
    require(lines and lines[0].strip()=="package: "+package,'permission dump package mismatch')
    return sorted(line.strip() for line in lines[1:] if line.strip().startswith('uses-permission'))
def invoke(tool,*args):
    require(tool.is_file() and os.access(tool,os.X_OK),'required SDK tool missing')
    try:
        r=subprocess.run([str(tool),*map(str,args)],check=True,timeout=60,
                         stdout=subprocess.PIPE,stderr=subprocess.PIPE,env={**os.environ,'LC_ALL':'C'},text=True)
    except (subprocess.CalledProcessError,subprocess.TimeoutExpired) as e:
        raise ValueError('SDK inspection failed') from e
    require(len(r.stdout)<=2_000_000,'SDK inspection output too large')
    return r.stdout
def verify_inventory(bt,paths,hashes,cert):
    labels=('baseline','candidate','atlas')
    require(set(paths)==set(labels) and set(hashes)==set(labels),'exact three-artifact inventory required')
    require(all(valid_pin(hashes[k]) for k in labels) and len(set(hashes.values()))==3,'distinct pinned APK digests required')
    require(valid_pin(cert),'invalid study signer digest')
    recorded={}
    with tempfile.TemporaryDirectory(prefix='physical-pilot-inventory-') as name:
        temp=Path(name)
        for k in labels:
            path=temp/(k+'.apk')
            size=snapshot(paths[k],path,hashes[k])
            signer_from(invoke(bt/'apksigner','verify','--verbose','--print-certs',path),cert)
            expected=ATLAS if k=='atlas' else BASELINE_APP
            badging_from(invoke(bt/'aapt','dump','badging',path),expected)
            perms=permission_lines(invoke(bt/'aapt','dump','permissions',path),expected[0])
            recorded[k]=dict(bytes=size,package=expected[0],version=expected[2],
                             expected_digest_matched=True,expected_signer_matched=True,permissions=perms)
    require(not recorded['atlas']['permissions'],'fixture unexpectedly requests permissions')
    require(recorded['baseline']['permissions']==recorded['candidate']['permissions'],'client permissions differ')
    for item in recorded.values():item['permission_count']=len(item.pop('permissions'))
    return dict(inventory_checks_passed=True,artifacts=recorded,
        matches_expected_study_signer=True,app_permissions_match=True,fixture_permissions=0,
        physical_device_runs=0,actual_model_calls=0,physical_speedup_ratio=None,
        limit='Checks local signed snapshots only; provenance, device isolation, authorization and independently reviewed actual installation remain external.')
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--sdk',required=True,type=Path)
    p.add_argument('--study-cert-sha256',required=True)
    for k in ('baseline','candidate','atlas'):
        p.add_argument('--'+k+'-apk',required=True,type=Path);p.add_argument('--'+k+'-sha256',required=True)
    a=p.parse_args()
    try:
        report=verify_inventory(a.sdk/'build-tools'/'35.0.0',
            {k:getattr(a,k+'_apk') for k in ('baseline','candidate','atlas')},
            {k:getattr(a,k+'_sha256') for k in ('baseline','candidate','atlas')},a.study_cert_sha256)
    except (ValueError,OSError) as exc:p.exit(2,'rejected: '+str(exc)+'\n')
    print(json.dumps(report,sort_keys=True,indent=2))
if __name__=='__main__':main()
