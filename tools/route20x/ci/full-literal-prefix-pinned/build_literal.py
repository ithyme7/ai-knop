#!/usr/bin/env python3
"""Compare untouched 10.6 directly against the already witnessed bounded prefix candidate.
Do not multiply ratios of different experimental references. Owned synthetic AVD only.
"""
import argparse,importlib.util,json,tempfile,shutil,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('study_recipe',HERE.parent.parent/'study-build'/'build.py')
recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
BASE_APK='5dbd0c122ea6325db148f71d97182e1606559dd751dbaa601205552cfb03d44c'
BASE_SOURCE='8c41c781952db060dda44c4a16899c15216ea7b4cb3d4c0b969926b11ef09fae'
CAND_APK='19b754ad355480b5689754d95fab31b26514ca3f88b2f3dd3ffbc33910f19872'
CAND_SOURCE='5051c2c6d54ede5b70a3d4f8b7fc2c5f3aae4c0a1bce883b8670bff192a52ca3'
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('checkout',type=Path);p.add_argument('--sdk',required=True,type=Path);p.add_argument('--output',required=True,type=Path)
    a=p.parse_args();repo=a.checkout.resolve();a.output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='direct-pinned-prefix-') as name:
        temp=Path(name);reference=temp/'verified-reference';reference.mkdir()
        recipe.run((sys.executable,HERE.parent/'full-literal-prefix-reobserve'/'build_literal.py',repo,'--sdk',a.sdk.resolve(),'--output',reference))
        candidate=reference/'candidate-unsigned.apk'
        recipe.require(recipe.sha(candidate)==CAND_APK,'validated candidate changed')
        recipe.archive(repo,recipe.BASELINE,'ai-knop',temp/'baseline')
        baseline=temp/'baseline'/'ai-knop'
        recipe.require(recipe.source_inputs(baseline)['sha256']==BASE_SOURCE,'unmodified pinned 10.6 source changed')
        result=recipe.build_apk(baseline,temp/'base-build',a.sdk.resolve(),a.output.resolve()/'baseline-unsigned.apk')
        recipe.require(result['apk_sha256']==BASE_APK and result['compiled_class_count']==156,'unmodified pinned APK differs')
        shutil.copyfile(candidate,a.output.resolve()/'candidate-unsigned.apk')
        print(json.dumps(dict(measurement='direct unmodified pinned 10.6 vs validated bounded prefix reobservation',pinned_source=recipe.BASELINE,
            arms={'baseline':dict(apk_sha256=BASE_APK,source_sha256=BASE_SOURCE,compiled_class_count=156),
                  'candidate':dict(apk_sha256=CAND_APK,source_sha256=CAND_SOURCE,compiled_class_count=184)},
            candidate_reference_run=52117531199,actual_model_calls=0,physical_device_runs=0)))
if __name__=='__main__':main()
