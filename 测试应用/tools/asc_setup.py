"""Registers the two bundle IDs and prints the team ID and whether the app record exists.

Reads ASC_KEY_ID, ASC_ISSUER_ID and the key file path in ASC_KEY_PATH. Writes TEAM_ID and APP_EXISTS to GITHUB_OUTPUT.
"""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request
import jwt

API = "https://api.appstoreconnect.apple.com/v1/"
IDS = {"ca.callertest.app": "CallerTest", "ca.callertest.app.calldir": "CallerTest CallDir"}

now = int(time.time())
token = jwt.encode({"iss": os.environ["ASC_ISSUER_ID"].strip(), "iat": now, "exp": now + 900, "aud": "appstoreconnect-v1"},
                   open(os.environ["ASC_KEY_PATH"]).read(), algorithm="ES256", headers={"kid": os.environ["ASC_KEY_ID"].strip()})


def call(path, body=None):
    request = urllib.request.Request(API + path, data=json.dumps(body).encode() if body else None,
                                     headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        errors = json.loads(e.read() or b"{}").get("errors", [])
        sys.exit(f"App Store Connect said {e.code}: " + "; ".join(x.get("detail", "") for x in errors))


team = None
for identifier, name in IDS.items():
    query = urllib.parse.urlencode({"filter[identifier]": identifier, "limit": 200})
    found = [x for x in call("bundleIds?" + query)["data"] if x["attributes"]["identifier"] == identifier]
    if not found:
        found = [call("bundleIds", {"data": {"type": "bundleIds", "attributes": {"identifier": identifier, "name": name, "platform": "IOS"}}})["data"]]
        print("registered", identifier)
    team = found[0]["attributes"]["seedId"]

apps = call("apps?" + urllib.parse.urlencode({"filter[bundleId]": "ca.callertest.app"}))["data"]
exists = any(x["attributes"]["bundleId"] == "ca.callertest.app" for x in apps)
with open(os.environ["GITHUB_OUTPUT"], "a") as f:
    f.write(f"TEAM_ID={team}\nAPP_EXISTS={'yes' if exists else 'no'}\n")
print("app record exists:", exists)
