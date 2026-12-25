"""Step 2: pass a reply when most of its content words appear in the help article.
A cheap groundedness check with no model."""
import re

STOP = set("""a an the and or but if to of in on at for with by from is are was were be been it its this that
these those you your we our us i me my they them their can can't cannot do does don't not no yes so as
then than there here will would just also any all each every more most other some such only own same
too very s t please thanks thank hope help have has had get got let know which who what when where how""".split())
THRESHOLD = 0.6


def words(text):
    return {w for w in re.findall(r"[a-z0-9']+", text.lower()) if w not in STOP and len(w) > 2}


def solve(item: dict, llm) -> dict:
    reply, source = words(item["reply"]), words(item["article"] + " " + item["question"])
    share = len(reply & source) / max(1, len(reply))
    return {"verdict": "pass" if share >= THRESHOLD else "fail"}
