"""Read the route registry through Portless 0.15 and 0.18."""
import json
import re
import subprocess
import sys
from urllib.parse import urlsplit


ROUTE_LINE = re.compile(r"(https?://\S+)\s+->\s+\S+\s+\((?:alias|pid ([0-9]+))\)(?: up .+)?")
DETAIL_LINE = re.compile(r"(?:Host|tailscale|funnel|cloudflare|ngrok): \S+")


def parse_routes(output):
    output = output.strip()
    if output.startswith("{"):
        routes = json.loads(output)["routes"]
        if not isinstance(routes, list):
            raise ValueError("invalid route list")
        for route in routes:
            url, pid = route["url"], route["pid"]
            if not isinstance(url, str) or urlsplit(url).hostname != route["hostname"] or type(pid) is not int or pid < 0:
                raise ValueError("invalid route identity")
            yield url, pid
        return

    lines = output.splitlines()
    if lines == ["No active routes.", "Start an app with: portless <name> <command>"]:
        return
    if not lines or lines[0] != "Active routes:":
        raise ValueError("unexpected text route list")
    for raw in lines[1:]:
        line = raw.strip()
        if match := ROUTE_LINE.fullmatch(line):
            yield match[1], int(match[2] or 0)
        elif line and not DETAIL_LINE.fullmatch(line):
            raise ValueError("unrecognized route entry")


def main():
    cli = sys.argv[1]
    hosts = set(sys.argv[2:])
    try:
        result = subprocess.run([cli, "list", "--json"], capture_output=True, text=True, timeout=10)
        if result.returncode or result.stderr.strip():
            raise ValueError("Portless list reported an error or warning")
        wanted_routes = {}
        for url, pid in parse_routes(result.stdout):
            parsed = urlsplit(url)
            if parsed.scheme not in {"http", "https"} or not parsed.hostname:
                raise ValueError("invalid route URL")
            if parsed.hostname in hosts:
                if parsed.hostname in wanted_routes:
                    raise ValueError("duplicate TRR hostname")
                wanted_routes[parsed.hostname] = (url, pid)
        for url, pid in wanted_routes.values():
            print(f"{url}\t{pid}")
    except (OSError, subprocess.TimeoutExpired, ValueError, KeyError, TypeError) as error:
        print(f"[dev-portless] ERROR: Could not verify the Portless route list ({error}).", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
