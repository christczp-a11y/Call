"""Writes the App Store Connect key from ASC_KEY_P8 to a file only this user can read.

A web form may turn the line breaks of the .p8 file into spaces or drop them, and the whole file may have been pasted as base64. All of these work.
Usage: key_file.py FILE
"""
import base64, os, re, sys


def pem(text):
    text = text.strip().strip('"').replace("\\n", "\n")
    if "BEGIN" not in text:
        try:
            inner = base64.b64decode(re.sub(r"\s", "", text), validate=True)
            if b"BEGIN" in inner: text = inner.decode()
        except ValueError: pass
    body = re.sub(r"-----[A-Z ]+-----|\s", "", text)
    try: size = len(base64.b64decode(body, validate=True))
    except ValueError: size = 0
    if not 60 < size < 400: sys.exit("ASC_KEY_P8 does not hold the text of a .p8 file.")
    return "-----BEGIN PRIVATE KEY-----\n" + "\n".join(body[i:i + 64] for i in range(0, len(body), 64)) + "\n-----END PRIVATE KEY-----\n"


if __name__ == "__main__":
    text = pem(os.environ.get("ASC_KEY_P8", ""))
    with open(os.open(sys.argv[1], os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f: f.write(text)
