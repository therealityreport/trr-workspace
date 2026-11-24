"""Exercise the dedicated launcher with isolated route and process fixtures."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parent


class ManagedPortlessTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.app = self.root / "TRR-APP"
        self.scripts = self.root / "scripts"
        self.bin = self.root / "preferred bin"
        self.state = self.root / ".logs/workspace/portless-managed"
        self.sockets = self.root / "screen"
        for directory in (self.app, self.scripts / "lib", self.bin, self.state, self.sockets):
            directory.mkdir(parents=True)
        self.sockets.chmod(0o700)
        self.env = dict(os.environ, PATH=f"{self.bin}:{os.defpath}:/usr/sbin",
                        HOME=str(self.root), TRR_TEST_FIXTURE=str(self.root), SCREENDIR=str(self.sockets),
                        TRR_PORTLESS_READY_TIMEOUT_SECONDS="8")
        for name in ("PORTLESS_PORT", "TRR_PORTLESS_BIN", "TRR_PORTLESS_WEB_SESSION",
                     "TRR_PORTLESS_API_SESSION", "TRR_PORTLESS_WORDLE_SESSION"):
            self.env.pop(name, None)
        for relative in ("dev-portless-managed.sh", "lib/node-baseline.sh",
                         "lib/portless-managed-routes.py"):
            shutil.copy(SOURCE / relative, self.scripts / relative)
        shutil.copy(SOURCE.parent / "TRR-APP/package.json", self.app / "package.json")
        (self.app / ".nvmrc").write_text("24.22.2\n")
        self.script(self.scripts / "portless-repair.sh", 'test "$TRR_PORTLESS_BIN" = "$(command -v portless)"\nprintf repaired > "$TRR_TEST_FIXTURE/repaired"')
        self.script(self.bin / "node", 'if [ "$1" = "--version" ]; then echo v24.22.2; fi')
        self.script(self.bin / "portless", '''
case "$1" in
    --version) echo 0.18.1 ;;
    list) cat "$TRR_TEST_FIXTURE/routes" ;;
    *) exit 99 ;;
esac
''')
        self.routes = self.root / "routes"
        self.routes.write_text('{"routes":[]}\n')
        self.script(self.bin / "screen", '''
case "$1" in
    -ls) cat "$TRR_TEST_FIXTURE/screen-list" ;;
    -S)
        test "$3 $4 $5 $6" = "-p 0 -X stuff"
        test "$7" = "$(printf '\003')"
        echo "$2" >> "$TRR_TEST_FIXTURE/stopped"
        printf 'No Sockets found in fixture.\n' > "$TRR_TEST_FIXTURE/screen-list"
        ;;
    *) echo "unexpected screen operation" >> "$TRR_TEST_FIXTURE/unexpected"; exit 99 ;;
esac
''')
        self.script(self.bin / "ps", 'echo "Tue Nov 24 11:12:01 2026"')
        (self.root / "screen-list").write_text("There are screens on:\n"
                                                "\t123.trr-portless-web\t(Detached)\n")

    def script(self, path, body):
        path.write_text("#!/bin/sh\nset -eu\n" + body + "\n")
        path.chmod(0o700)

    def launch(self, action):
        return subprocess.run(["/bin/bash", self.scripts / "dev-portless-managed.sh", action],
                              capture_output=True, text=True, env=self.env,
                              cwd=self.root, timeout=15)

    def assert_no_mutation(self):
        for path in ("stopped", "unexpected", "repaired"):
            self.assertFalse((self.root / path).exists(), path)

    def test_occupied_legacy_and_json_routes_precede_session_changes(self):
        for route_list in (
            "\nActive routes:\n\n  https://trr.localhost  ->  localhost:3000  (pid 432) up 1m\n",
            json.dumps({"routes": [{"hostname": "admin.trr.localhost", "url": "https://admin.trr.localhost",
                                    "port": 3000, "pid": 0, "registeredAt": 1}]}),
        ):
            with self.subTest(route_list=route_list):
                self.routes.write_text(route_list)
                result = self.launch("start")
                self.assertEqual(result.returncode, 2, result)
                self.assertIn("Occupied route", result.stderr)
                self.assert_no_mutation()

    def test_unrecognized_route_output_is_not_vacancy(self):
        self.routes.write_text("could not open the registry\n")
        result = self.launch("start")
        self.assertEqual(result.returncode, 2, result)
        self.assertIn("Could not verify the Portless route list", result.stderr)
        self.assert_no_mutation()

    def test_session_name_collision_without_route_is_preserved(self):
        self.routes.write_text("No active routes.\nStart an app with: portless <name> <command>\n")
        result = self.launch("start")
        self.assertEqual(result.returncode, 2, result)
        self.assertIn("already exists", result.stderr)
        self.assert_no_mutation()

    def test_live_next_lock_is_left_untouched(self):
        (self.root / "screen-list").write_text("No Sockets found in fixture.\n")
        lock = self.app / "apps/web/.next/dev/lock"
        lock.parent.mkdir(parents=True)
        lock.write_text("existing lock")
        self.script(self.bin / "lsof", "echo 432")
        result = self.launch("start")
        self.assertEqual(result.returncode, 2, result)
        self.assertIn("Next.js dev lock", result.stderr)
        self.assertEqual(lock.read_text(), "existing lock")
        self.assert_no_mutation()

    def test_stop_requires_matching_checkout_and_start_time(self):
        record = self.state / "123.trr-portless-web"
        for contents in (
            None,
            f"{self.root}\nTue Nov 24 11:12:00 2026\n",
            "/another/checkout\nTue Nov 24 11:12:01 2026\n",
        ):
            with self.subTest(contents=contents):
                if contents:
                    record.write_text(contents)
                result = self.launch("stop")
                self.assertEqual(result.returncode, 2, result)
                self.assertIn("not verified", result.stderr)
                self.assert_no_mutation()
        record.write_text(f"{self.root}\nTue Nov 24 11:12:01 2026\n")
        result = self.launch("stop")
        self.assertEqual(result.returncode, 0, result)
        self.assertEqual((self.root / "stopped").read_text(), "123.trr-portless-web\n")
        self.assertFalse(record.exists())

    @unittest.skipUnless(shutil.which("screen"), "screen required for detached-session integration")
    def test_managed_start_stop_preserves_real_screen_identity_and_preferred_cli(self):
        # Use actual isolated screen sockets with inert fixture apps and registry.
        (self.bin / "screen").unlink()
        (self.bin / "screen").symlink_to(shutil.which("screen"))
        (self.bin / "ps").unlink()
        self.script(self.bin / "corepack", '''
test "$1" = pnpm@11.28.9
shift
if [ "$1" = run ]; then
    /bin/sh -c "$(python3 -c 'import json,sys; print(json.load(open("package.json"))["scripts"][sys.argv[1]])' "$2")"
else
    test "$*" = "-C apps/vue-wordle run dev"
fi
''')
        self.script(self.bin / "portless", '''
case "$1" in
    --version) echo 0.18.1 ;;
    list)
        python3 -c 'import glob,json,os
routes = [json.load(open(path)) for path in glob.glob(os.environ["TRR_TEST_FIXTURE"] + "/*.route")]
print(json.dumps({"routes": routes}))'
        ;;
    trr|api.trr|wordle.trr)
        test "$PORTLESS_WILDCARD" = 1
        file="$TRR_TEST_FIXTURE/$1.route"
        printf '{"hostname":"%s.localhost","url":"https://%s.localhost","pid":%s}' "$1" "$1" "$$" > "$file"
        trap 'rm -f "$file"; exit' HUP TERM INT
        if [ "$1" = wordle.trr ]; then
            shift
            test "$1 $2 $3" = "--app-port 5173 --"
            shift 3
            "$@"
        fi
        for attempt in $(seq 1 100); do sleep 0.2; done
        rm -f "$file"
        ;;
    *) exit 99 ;;
esac
''')
        self.addCleanup(self.launch, "stop")
        result = self.launch("start")
        logs = {path.name: path.read_text() for path in self.state.parent.glob("portless-*.log")}
        self.assertEqual(result.returncode, 0, (result, logs))
        self.assertIn("https://admin.trr.localhost", result.stdout)
        self.assertEqual(len(list(self.state.iterdir())), 3)
        stopped = self.launch("stop")
        self.assertEqual(stopped.returncode, 0, stopped)
        self.assertEqual(len(list(self.state.iterdir())), 0)
        self.assertFalse(list(self.root.glob("*.route")))


if __name__ == "__main__":
    unittest.main()
