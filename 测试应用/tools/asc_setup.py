"""Registers the three bundle IDs and prints the team ID and whether the app record exists.

Writes TEAM_ID and APP_EXISTS to GITHUB_OUTPUT.
"""
import os, urllib.parse
from asc import call

IDS = {"ca.callertest.app": "CallerTest", "ca.callertest.app.calldir": "CallerTest CallDir", "ca.callertest.app.tollfree": "CallerTest Toll-free"}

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
