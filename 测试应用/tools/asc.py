"""Calls the App Store Connect API with the key in ASC_KEY_ID, ASC_ISSUER_ID and the file ASC_KEY_PATH."""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request
import jwt

API = "https://api.appstoreconnect.apple.com/v1/"

now = int(time.time())
token = jwt.encode({"iss": os.environ["ASC_ISSUER_ID"].strip(), "iat": now, "exp": now + 900, "aud": "appstoreconnect-v1"},
                   open(os.environ["ASC_KEY_PATH"]).read(), algorithm="ES256", headers={"kid": os.environ["ASC_KEY_ID"].strip()})


def call(path, body=None):
    request = urllib.request.Request(API + path, data=json.dumps(body).encode() if body else None,
                                     headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=30) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        errors = json.loads(e.read() or b"{}").get("errors", [])
        sys.exit(f"App Store Connect said {e.code}: " + "; ".join(x.get("detail", "") for x in errors))
