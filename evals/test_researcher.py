import asyncio

from orchestrator.nodes.researcher import researcher_node


def test_researcher_finds_relevant_context(tmp_path):
    (tmp_path / "ExampleTest.java").write_text("class ExampleTest {}", encoding="utf-8")

    async def run():
        return await researcher_node({
            "objective": "fix ExampleTest failure",
            "worktree_path": str(tmp_path),
        })

    result = asyncio.run(run())
    assert result["research_context"] == ["ExampleTest.java"]
