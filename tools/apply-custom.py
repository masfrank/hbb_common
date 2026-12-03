#!/usr/bin/env python3
"""Apply the RustDesk fork's hbb_common customizations.

Only two things are customized here:

  * RENDEZVOUS_SERVERS / RS_PUB_KEY come from the build-time environment
    (CUSTOM_RENDEZVOUS_SERVER, CUSTOM_RS_PUB_KEY)
  * the service ports move off the public 21114-21119 range to 31264-31269

Run from the hbb_common repo root. Safe to re-run.
"""

import io
import os
import re
import sys

PORT_MAP = {
    "21114": "31264",
    "21115": "31265",
    "21116": "31266",
    "21117": "31267",
    "21118": "31268",
    "21119": "31269",
}

COMMENT = "// Custom server configuration, injected at build time from GitHub Actions secrets"

EXPECTED = [
    'pub const RENDEZVOUS_SERVERS: &[&str] = &[env!("CUSTOM_RENDEZVOUS_SERVER")];',
    'pub const RS_PUB_KEY: &str = env!("CUSTOM_RS_PUB_KEY");',
    "pub const RENDEZVOUS_PORT: i32 = 31266;",
    "pub const RELAY_PORT: i32 = 31267;",
    "pub const WS_RENDEZVOUS_PORT: i32 = 31268;",
    "pub const WS_RELAY_PORT: i32 = 31269;",
]

SRV_RE = re.compile(r"^pub const RENDEZVOUS_SERVERS: &\[&str\] = &\[.*\];$")
KEY_RE = re.compile(r'^pub const RS_PUB_KEY: &str = ".*";$')
PORT_RE = re.compile(r"^(pub const (?:WS_)?(?:RENDEZVOUS_|RELAY_)PORT: i32 = )(\d+);$")
LITERAL_RE = re.compile(r"2111[4-9]")


def patch_config(path):
    out, hits = [], {"srv": 0, "key": 0, "port": 0}
    for line in io.open(path, encoding="utf-8", newline="").read().splitlines(True):
        stripped = line.rstrip("\r\n")
        eol = line[len(stripped) :]
        if SRV_RE.match(stripped):
            if "CUSTOM_RENDEZVOUS_SERVER" in stripped:
                out.append(line)
                continue
            if not out or out[-1].rstrip("\r\n") != COMMENT:
                out.append(COMMENT + eol)
            out.append(
                'pub const RENDEZVOUS_SERVERS: &[&str] = &[env!("CUSTOM_RENDEZVOUS_SERVER")];' + eol
            )
            hits["srv"] += 1
        elif KEY_RE.match(stripped):
            out.append('pub const RS_PUB_KEY: &str = env!("CUSTOM_RS_PUB_KEY");' + eol)
            hits["key"] += 1
        elif PORT_RE.match(stripped):
            m = PORT_RE.match(stripped)
            if m.group(2) in PORT_MAP:
                out.append(m.group(1) + PORT_MAP[m.group(2)] + ";" + eol)
            else:
                out.append(line)
            hits["port"] += 1
        else:
            out.append(line)
    io.open(path, "w", encoding="utf-8", newline="").write("".join(out))
    return hits


def patch_literals(path):
    src = io.open(path, encoding="utf-8", newline="").read()
    new, n = LITERAL_RE.subn(lambda m: PORT_MAP[m.group(0)], src)
    if n:
        io.open(path, "w", encoding="utf-8", newline="").write(new)
    return n


def main():
    hits = patch_config("src/config.rs")
    print("src/config.rs: servers=%d key=%d ports=%d" % (hits["srv"], hits["key"], hits["port"]))

    for root, dirs, files in os.walk("."):
        dirs[:] = [d for d in dirs if d not in (".git", "target")]
        for name in sorted(files):
            if name.endswith(".rs"):
                path = os.path.join(root, name)
                n = patch_literals(path)
                if n:
                    print("%s: %d port literals" % (path, n))

    cfg = io.open("src/config.rs", encoding="utf-8").read()
    missing = [s for s in EXPECTED if s not in cfg]
    if missing:
        print("ERROR: src/config.rs is missing: %s" % ", ".join(missing), file=sys.stderr)
        return 1
    print("OK: hbb_common customizations complete")
    return 0


if __name__ == "__main__":
    sys.exit(main())
