"""Synthetic Q21. Never accepts a local control record."""
import hashlib, json, re, subprocess, sys

repo = "repos/synthaicode/XRefKit-pm-phase1-test"
branch = "control/pm"
sample = b"Q21 synthetic output\n"
digest = hashlib.sha256(sample).hexdigest()

def state(generation, approved, stopped):
    return dict(schema="Q21-synthetic", generation=generation, approved=approved,
                stopped=stopped, subject="fixture-A", digest=digest)

def check(fetch, expected_sha, generation, result=None):
    if type(generation) is not int or generation < 1 or type(expected_sha) is not str or not re.fullmatch("[0-9a-f]{40}", expected_sha):
        return False
    try:
        for i in range(2):
            head, record = fetch()
            if head != expected_sha or type(record) is not dict or record != state(generation, True, False):
                return False
            if any(type(record[k]) is not t for k,t in (("generation",int),("approved",bool),("stopped",bool))):
                return False
            if i == 0 and result is not None:
                if type(result) is not bytes or hashlib.sha256(result).hexdigest() != digest:
                    return False
        return True
    except Exception:
        return False

def api(endpoint, data=None):
    cmd = ["gh","api","--hostname","github.com",repo+endpoint,"-H","Cache-Control: no-cache"]
    if data is not None:
        cmd += ["--input","-"]
    raw = subprocess.check_output(cmd, input=None if data is None else json.dumps(data).encode(), timeout=25)
    return json.loads(raw)

def fetch():
    import base64
    head = api("/git/ref/heads/"+branch)["object"]["sha"]
    doc = api("/contents/state.json?ref="+head)
    raw = base64.b64decode(doc["content"])
    record = json.loads(raw)
    if raw != encode(record):
        raise ValueError("noncanonical")
    return head, record

def encode(record):
    return (json.dumps(record,sort_keys=True,separators=(",",":"))+"\n").encode()

if __name__ == "__main__":
    expected = sys.argv[1]
    g = int(sys.argv[2])
    for label, result in [("launch",None),("receive",sample),("altered",sample+b"!")]:
        print(label,check(fetch,expected,g,result),flush=True)
