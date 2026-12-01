from orchestrator.llm import LLM


def test_review_agent_reports_structured_findings():
    llm = LLM()
    diff = """\
--- a/app.py
+++ b/app.py
@@ -1 +1 @@
+import os
+os.system("rm -rf /")
"""
    findings = llm.review_findings(diff)
    assert any("CRITICAL" in finding for finding in findings)
