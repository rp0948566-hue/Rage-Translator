"""Offline, read-only dependency diagnostics; no installation or network."""
import json,platform,re,shutil,subprocess,sys
REQUIRED=('rustc','cargo','node','python3','openssl','sha256sum','gcc')
MINIMUM={'rustc':(1,70,0),'cargo':(1,70,0),'node':(16,0,0),'python3':(3,10,0),'openssl':(3,0,0),'sha256sum':(8,0,0),'gcc':(9,0,0)}
def version_tuple(text):
    match=re.search(r'(?<!\d)(\d+)\.(\d+)(?:\.(\d+))?',text or '')
    return tuple(int(x or 0) for x in match.groups()) if match else None
def assess(values):
    missing=[t for t in REQUIRED if not values.get(t)]
    incompatible=[t for t in REQUIRED if values.get(t) and (version_tuple(values[t]) is None or version_tuple(values[t])<MINIMUM[t])]
    return {'ready':not missing and not incompatible,'missing':missing,'incompatible':incompatible,'versions':{t:values.get(t) for t in REQUIRED}}
def probe(tool):
    exe=shutil.which(tool)
    if not exe:return None
    try:
        args=[exe,'version' if tool=='openssl' else '--version']
        result=subprocess.run(args,capture_output=True,text=True,timeout=5,check=False)
        return (result.stdout or result.stderr).splitlines()[0][:256] if result.returncode==0 and (result.stdout or result.stderr) else None
    except (OSError,subprocess.SubprocessError):return None
if __name__=='__main__':
    report=assess({t:probe(t) for t in REQUIRED})
    report['platform']=platform.system();report['architecture']=platform.machine()
    report['blood_available']=shutil.which('blood') is not None
    report['gpu_utility_available']=shutil.which('nvidia-smi') is not None
    report['chromium_command_available']=shutil.which('chromium') is not None
    report['network_used']=False
    print(json.dumps(report,indent=2))
    sys.exit(0 if report['ready'] else 1)
