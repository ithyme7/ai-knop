"""Isolate heading-bound route identity patch; JVM only.
The Android discriminator producer is intentionally absent.
"""
import json,shutil,subprocess,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
def run(args,cwd=None):
    return subprocess.check_output([str(a) for a in args],cwd=cwd,text=True)
def main():
    root=HERE.parents[2]
    with tempfile.TemporaryDirectory(prefix='heading-route-') as name:
        work=Path(name);src=work/'tools/route20x/java';src.mkdir(parents=True)
        for file in ('RouteKernel.java','RouteTransferTest.java'):
            shutil.copyfile(root/'tools/route20x/java'/file,src/file)
        patch=HERE/'heading-routes.patch'
        run(['git','apply','--check',patch],work)
        run(['git','apply',patch],work)
        classes=work/'classes';classes.mkdir()
        run(['javac','-encoding','UTF-8','-source','8','-target','8','-d',classes,src/'RouteKernel.java',
            src/'RouteTransferTest.java',HERE/'RouteHeadingTest.java'])
        results={}
        for test in ('RouteTransferTest','RouteHeadingTest'):
            cmd=['java','-cp',classes,'route20x.'+test]
            a=json.loads(run(cmd));b=json.loads(run(cmd))
            if a!=b:raise ValueError('nonidentical JVM control result '+test)
            results.update(a)
        print(json.dumps(dict(measurement='isolated JVM heading-bound route identity',
            actual_model_calls=0,native_task_runs=0,physical_device_runs=0,controls=results),indent=2))
if __name__=='__main__':main()
