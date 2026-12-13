"""Record the page inventory: the code pages are not in the transcription at all."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def main():
    have = {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}
    plan = [
        dict(kind="experiment", id="EXP-533-PAGE-INVENTORY", lane="527",
             question="Which pages are actually present in the transcription this campaign's instruments read, and are "
                      "the code pages among them?",
             method="Parse the master transcription with lane_384's parser and count, for every one of its pages, the rune "
                    "characters and any non-rune non-space characters; then flag pages that are mostly digits.",
             result="73 pages and 15 933 runes.  Page 66 is the only page with no runes at all, there are no non-rune "
                    "characters anywhere in the transcription, and no page is mostly digits.  So the code pages - 256 "
                    "two-digit codes on 66, 104 on 67 - are not in this data in any form.",
             verdict="negative", artifact="analysis/lane_527_inventory.json"),
        dict(kind="claim", id="K-COR-86", section="1. Corpus and transcription", lane="527",
             epistemic="established",
             text="The code pages are not in the transcription this campaign reads: page 66 is the only page with no runes "
                  "at all, no page anywhere in the transcription carries a non-rune character, and no page is mostly "
                  "digits - across 73 pages and 15 933 runes.  So the 256 two-digit codes on page 66 and the 104 on page "
                  "67 exist only in the images.",
             detail="Recorded because the map listed the code pages as an untested modality and it is easy to read that as "
                    "untried compute.  It is not: without a transcription of the codes there is nothing for any rune "
                    "instrument in this repository to point at, and the door is an image door - it needs a reader, not a "
                    "search.  That also means K-OPEN-07's magic-square item and the code-page item are not the same kind "
                    "of task, and the second one cannot be closed by a lane.",
             evidence=["analysis/lane_527_page_inventory.py", "analysis/lane_527_inventory.json"],
             exp="EXP-533-PAGE-INVENTORY"),
    ]
    for item in plan:
        if item["id"] in have:
            print("present", item["id"])
            continue
        if item["kind"] == "experiment":
            cmd = LED + ["experiment", "--id", item["id"], "--question", item["question"], "--method", item["method"],
                         "--result", item["result"], "--verdict", item["verdict"], "--artifact", item["artifact"],
                         "--lane", str(item["lane"])]
        else:
            cmd = LED + ["claim", "--id", item["id"], "--section", item["section"], "--lane", str(item["lane"]),
                         "--epistemic", item["epistemic"], "--text", item["text"], "--detail", item["detail"],
                         "--experiment", item["exp"]]
            for ev in item["evidence"]:
                cmd += ["--evidence", ev]
        subprocess.run(cmd, check=True)
        print("recorded", item["id"])
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(LED + ["check"], capture_output=True, text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
