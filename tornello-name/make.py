import base64, hashlib, io, json, os, sys, urllib.error, urllib.request, zipfile
TOKEN = os.environ["ACTIONS_RUNTIME_TOKEN"]
SERVICE = os.environ["ACTIONS_RESULTS_URL"].rstrip("/") + "/twirp/github.actions.results.api.v1.ArtifactService/"
NAMES = ["tornello-plain", "x/../../y", "../tornello-up", "tornello/inner", "/tornello-abs"]

def ids():
    part = TOKEN.split(".")[1]
    scopes = json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4))).get("scp", "")
    for s in scopes.split(" "):
        p = s.split(":")
        if p[0] == "Actions.Results" and len(p) == 3:
            return {"workflow_run_backend_id": p[1], "workflow_job_run_backend_id": p[2]}
    sys.exit("no scope that names the run and the job")

def call(method, body):
    req = urllib.request.Request(SERVICE + method, data=json.dumps({**ids(), **body}).encode(), method="POST",
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + TOKEN,
                 "User-Agent": "tornello-axiom-test"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, {"error": json.loads(e.read()).get("msg", "no message")}
        except ValueError:
            return e.code, {"error": "no JSON"}

def make(name, entry):
    status, r = call("CreateArtifact", {"name": name, "version": 7, "mime_type": "application/zip"})
    if status != 200 or r.get("ok") is not True or "signed_upload_url" not in r:
        return "refused by CreateArtifact %s %s" % (status, r.get("error"))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(entry, name + "\n")
    data = buf.getvalue()
    put = urllib.request.Request(r["signed_upload_url"], data=data, method="PUT",
        headers={"x-ms-blob-type": "BlockBlob", "x-ms-blob-content-type": "application/zip",
                 "Content-Type": "application/zip"})
    try:
        with urllib.request.urlopen(put, timeout=60):
            pass
    except urllib.error.HTTPError as e:
        return "upload failed %s" % e.code
    status, f = call("FinalizeArtifact", {"name": name, "size": str(len(data)),
        "hash": "sha256:" + hashlib.sha256(data).hexdigest()})
    if status != 200 or f.get("ok") is not True:
        return "refused by FinalizeArtifact %s %s" % (status, f.get("error"))
    return "taken"

for i, name in enumerate(NAMES):
    print("RESULT name", json.dumps(name), "of tornello-f%d.txt" % i, make(name, "tornello-f%d.txt" % i), flush=True)
