"""Record the push diagnosis: WSL's outbound path is broken, Windows reaches GitHub, and the workaround is Windows git."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


CLAIMS = [
    dict(id="K-INST-144", section="3. Instruments and their limits", lane="502", epistemic="established",
         text="Seven commits sat unpushed for hours because WSL has no working outbound path: from inside it, curl reaches "
              "neither github.com nor example.com, while Windows' own curl gets 200 from github.com, DNS resolves correctly "
              "(140.82.121.3) and no proxy is configured anywhere - Windows ProxyEnable is 0, winhttp says direct, no proxy "
              "variables in the WSL environment, and no local proxy port is listening.  The workaround that works is to push "
              "with the Windows client, '/mnt/c/Program Files/Git/cmd/git.exe', on the same repository, which brought both refs "
              "to the local head.",
         detail="Written down because the obvious diagnosis was wrong twice: the first guess was a proxy on the Windows side "
                "and the second was a Windows proxy the WSL side could not see - both false, and the distinguishing test is "
                "one line, curl from each side against the same host.  The general rule for this repository: when a push "
                "fails, do not retry it in a loop, test reachability from both operating systems and use the client that "
                "reaches.  Nothing was lost: all seven commits were local and the push was a fast-forward, "
                "e885ab4..bb204a6 on master and on the audit branch.",
         evidence=["analysis/map-ledger.jsonl"]),
]


def main():
    have = ids()
    for c in CLAIMS:
        if c["id"] in have:
            print("present", c["id"])
            continue
        cmd = LED + ["claim", "--id", c["id"], "--section", c["section"], "--lane", str(c["lane"]),
                     "--epistemic", c["epistemic"], "--text", c["text"], "--detail", c["detail"]]
        for ev in c["evidence"]:
            cmd += ["--evidence", ev]
        subprocess.run(cmd, check=True)
        print("recorded", c["id"])
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(LED + ["check"], capture_output=True, text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
