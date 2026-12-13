# Push diagnosis, 13 December 2026

Seven commits sat unpushed. The first two guesses were wrong: a proxy on the Windows side, then a Windows proxy WSL could
not see. Neither existed.

What is true, measured in one pass:

| test | WSL | Windows |
|---|---|---|
| `curl https://github.com` | no response | 200 |
| `curl https://example.com` | no response | (not tested) |
| DNS for github.com | resolves, 140.82.121.3 / .4 | - |
| `ProxyEnable` in HKCU Internet Settings | - | 0 |
| `netsh winhttp show proxy` | - | direct, no proxy |
| proxy variables in the environment | none | - |
| local proxy ports (7890, 7897, 1080, 10809, 8080, …) | - | nothing listening |

So WSL has no working outbound path while Windows is fine - a broken NAT or virtual-network state, not a proxy problem.

Workaround that works, and the one to use first next time: push with the Windows client on the same working tree.

    cd /mnt/c/.../repo/liber-primus
    '/mnt/c/Program Files/Git/cmd/git.exe' push origin HEAD:master HEAD:vibe/lp-audit-2026-12

That fast-forwarded both refs from e885ab4 to bb204a6. Rule for this repo: when a push stalls, test reachability from both
operating systems and use the client that reaches; do not retry the failing one in a loop.
