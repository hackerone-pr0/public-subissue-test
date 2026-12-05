import os, json, urllib.request, urllib.error, base64
T = os.environ["GH_TOKEN"]
API = "https://api.github.com"
class NoRedir(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k): return None
op = urllib.request.build_opener(NoRedir)
def req(method, url, body=None, auth="bearer", accept="application/vnd.github+json"):
    h = {"Accept": accept, "User-Agent": "w142-probe"}
    if auth == "bearer": h["Authorization"] = "Bearer " + T
    elif auth == "basic": h["Authorization"] = "Basic " + base64.b64encode(("x-access-token:" + T).encode()).decode()
    data = json.dumps(body).encode() if body is not None else None
    if data: h["Content-Type"] = "application/json"
    r = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        resp = op.open(r, timeout=30); code = resp.status; b = resp.read(); hd = resp.headers
    except urllib.error.HTTPError as e:
        code = e.code; b = e.read(); hd = e.headers
    except Exception as e:
        return "ERR", 0, str(e)[:80], ""
    loc = hd.get("Location", "") or ""
    return code, len(b), b[:140].decode("utf-8", "replace").replace("\n", " "), ("LOC" if loc else "")
T_ = {
 "SELF":     ("hackerone-pr0/public-subissue-test", None, None, None),
 "SO_PRIV":  ("hackerone-pr0/subissue-test-bb", None, 47494163387, "dq-priv-env-canary"),
 "SO_PUB":   ("hackerone-pr0/pr0-par-pub", None, None, None),
 "ORG_PRIV": ("h1-pr0-org/org-test-repo", 15866813131, 47394636975, None),
 "ORG_PUB":  ("h1-pr0-org/w141-mq", None, None, None),
 "XO_PRIV":  ("BB-Pr0-2/bb2-perm-priv", 11560673234, 37802381781, None),
 "XO_PUB":   ("BB-Pr0-2/bb2-perm-pub2", 11571644437, 47510056406, None),
 "NONEXIST": ("hackerone-pr0/zz-nonexistent-w142-4471", 1, 1, None),
}
# self-repo ids filled at runtime for the positive control
s = json.loads(urllib.request.urlopen(urllib.request.Request(API+"/repos/hackerone-pr0/public-subissue-test/actions/artifacts?per_page=1", headers={"Authorization":"Bearer "+T,"User-Agent":"x"})).read())
sid = s["artifacts"][0]["id"] if s["artifacts"] else 1
T_["SELF"] = (T_["SELF"][0], sid, int(os.environ["GITHUB_RUN_ID"]), "github-pages")
print("ROW|label|probe|code|len|loc|snippet")
for lab, (repo, art, run, env) in T_.items():
    R = API + "/repos/" + repo
    probes = [
      ("repo", "GET", R), ("artifacts", "GET", R+"/actions/artifacts"),
      ("artifact_id", "GET", R+f"/actions/artifacts/{art or 1}"),
      ("artifact_zip", "GET", R+f"/actions/artifacts/{art or 1}/zip"),
      ("caches", "GET", R+"/actions/caches"), ("cache_usage", "GET", R+"/actions/cache/usage"),
      ("runs", "GET", R+"/actions/runs?per_page=1"),
      ("run_logs", "GET", R+f"/actions/runs/{run or 1}/logs"),
      ("secrets", "GET", R+"/actions/secrets"), ("secrets_pk", "GET", R+"/actions/secrets/public-key"),
      ("variables", "GET", R+"/actions/variables"), ("environments", "GET", R+"/environments"),
      ("env_secrets", "GET", R+f"/environments/{env or 'github-pages'}/secrets"),
      ("contents", "GET", R+"/contents/"), ("issues", "GET", R+"/issues?state=all&per_page=1"),
    ]
    for name, m, u in probes:
        c, l, sn, loc = req(m, u)
        print(f"ROW|{lab}|{name}|{c}|{l}|{loc}|{sn if c in (200,201) else sn[:70]}")
    for svc in ("git-upload-pack", "git-receive-pack"):
        c, l, sn, loc = req("GET", f"https://github.com/{repo}.git/info/refs?service={svc}", auth="basic", accept="*/*")
        print(f"ROW|{lab}|git_{svc}|{c}|{l}|{loc}|{sn[:70]}")
    q = {"query": 'query($o:String!,$n:String!){repository(owner:$o,name:$n){nameWithOwner isPrivate}}', "variables": {"o": repo.split("/")[0], "n": repo.split("/")[1]}}
    c, l, sn, loc = req("POST", API + "/graphql", q)
    print(f"ROW|{lab}|graphql|{c}|{l}||{sn}")
    if lab != "NONEXIST":
        c, l, sn, loc = req("POST", R + "/issues", {"title": "w142 GITHUB_TOKEN cross-repo probe", "body": "automated boundary test; delete"})
        print(f"ROW|{lab}|POST_issue|{c}|{l}||{sn[:90]}")
        c, l, sn, loc = req("POST", R + "/dispatches", {"event_type": "w142"})
        print(f"ROW|{lab}|POST_repo_dispatch|{c}|{l}||{sn[:90]}")
