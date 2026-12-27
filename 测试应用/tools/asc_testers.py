"""Makes the account holder the only internal tester, so every uploaded build reaches their TestFlight app."""
import urllib.parse
from asc import call


def query(path, **filters):
    return call(path + "?" + urllib.parse.urlencode({f"filter[{k}]": v for k, v in filters.items()}))["data"]


app = query("apps", bundleId="ca.callertest.app")[0]["id"]
groups = [g for g in query("betaGroups", app=app) if g["attributes"]["isInternalGroup"]]
if groups:
    group = groups[0]["id"]
else:
    group = call("betaGroups", {"data": {"type": "betaGroups",
        "attributes": {"name": "Internal", "isInternalGroup": True, "hasAccessToAllBuilds": True},
        "relationships": {"app": {"data": {"type": "apps", "id": app}}}}})["data"]["id"]
    print("internal group created")

owner = query("users", roles="ACCOUNT_HOLDER")[0]["attributes"]
email = owner["username"]
print("::add-mask::" + email)
if query("betaTesters", email=email, betaGroups=group):
    print("account holder is already a tester")
else:
    call("betaTesters", {"data": {"type": "betaTesters",
        "attributes": {"email": email, "firstName": owner["firstName"], "lastName": owner["lastName"]},
        "relationships": {"betaGroups": {"data": [{"type": "betaGroups", "id": group}]}}}})
    print("account holder added as tester")
