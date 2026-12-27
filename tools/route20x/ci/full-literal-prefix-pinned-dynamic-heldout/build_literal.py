#!/usr/bin/env python3
"""Compare untouched 10.6 directly against the already witnessed prefix closed-review and bounded loading candidate.
Do not multiply ratios of different experimental references. Owned synthetic AVD only.
"""
import argparse,importlib.util,json,tempfile,shutil,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('study_recipe',HERE.parent.parent/'study-build'/'build.py')
recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
BASE_APK='5dbd0c122ea6325db148f71d97182e1606559dd751dbaa601205552cfb03d44c'
BASE_SOURCE='8c41c781952db060dda44c4a16899c15216ea7b4cb3d4c0b969926b11ef09fae'
CAND_APK='def4376bb47e2bc5c3fae02db9e568fceb50b8cc075eea28a5cb77ba7272a4b7'
CAND_SOURCE='c10a0d6f33a9ec04b8920cced4655219511ef95f7b1cb9d2fc9b1a6189a1a38e'
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('checkout',type=Path);p.add_argument('--sdk',required=True,type=Path);p.add_argument('--output',required=True,type=Path)
    a=p.parse_args();repo=a.checkout.resolve();a.output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='direct-pinned-prefix-') as name:
        temp=Path(name);reference=temp/'verified-reference';reference.mkdir()
        recipe.run((sys.executable,HERE.parent/'full-literal-prefix-load-wait'/'build_literal.py',repo,'--sdk',a.sdk.resolve(),'--output',reference))
        candidate=reference/'candidate-unsigned.apk'
        recipe.require(recipe.sha(candidate)==CAND_APK,'validated candidate changed')
        recipe.archive(repo,recipe.BASELINE,'ai-knop',temp/'baseline')
        baseline=temp/'baseline'/'ai-knop'
        recipe.require(recipe.source_inputs(baseline)['sha256']==BASE_SOURCE,'unmodified pinned 10.6 source changed')
        result=recipe.build_apk(baseline,temp/'base-build',a.sdk.resolve(),a.output.resolve()/'baseline-unsigned.apk')
        recipe.require(result['apk_sha256']==BASE_APK and result['compiled_class_count']==156,'unmodified pinned APK differs')
        shutil.copyfile(candidate,a.output.resolve()/'candidate-unsigned.apk')
        print(json.dumps(dict(measurement='direct unmodified pinned 10.6 vs validated closed review plus bounded loading candidate',pinned_source=recipe.BASELINE,
            arms={'baseline':dict(apk_sha256=BASE_APK,source_sha256=BASE_SOURCE,compiled_class_count=156),
                  'candidate':dict(apk_sha256=CAND_APK,source_sha256=CAND_SOURCE,compiled_class_count=189)},
            candidate_reference_run=52127542018,actual_model_calls=0,physical_device_runs=0)))
if __name__=='__main__':main()
