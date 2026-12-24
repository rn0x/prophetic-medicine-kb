from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

AGENTS = [
    "project-architect", "arabic-ocr-specialist", "historical-text-researcher", "hadith-references-researcher",
    "knowledge-taxonomy-engineer", "image-research-specialist", "data-engineer", "medical-safety-reviewer",
    "qa-release-engineer",
]

SKILLS = [
    "arabic-pdf-processing", "arabic-ocr-quality-control", "arabic-text-normalization",
    "classical-arabic-text-extraction", "historical-medical-knowledge-extraction", "hadith-extraction-takhrij",
    "entity-recognition-resolution", "medical-knowledge-taxonomy", "structured-knowledge-base-generation",
    "sqlite-database-engineering", "arabic-search-indexing", "image-extraction-cropping",
    "botanical-image-identification", "image-licensing-attribution", "source-citation-provenance",
    "data-quality-assurance", "rag-dataset-preparation", "training-dataset-generation",
    "open-source-documentation", "github-release-preparation",
]


def test_agents_present_v2_frontmatter():
    for a in AGENTS:
        p = ROOT / ".opencode/agents" / f"{a}.md"
        assert p.exists(), f"missing agent {a}"
        text = p.read_text(encoding="utf-8")
        assert text.startswith("---\n"), f"{a}: missing frontmatter"
        fm = text.split("---", 2)[1]
        assert "description:" in fm
        assert "mode: subagent" in fm
        body = text.split("---", 2)[2].strip()
        assert len(body) > 150, f"{a}: system prompt too thin"


def test_skills_present_with_discoverable_description():
    skill_root = ROOT / ".opencode/skills"
    for s in SKILLS:
        p = skill_root / s / "SKILL.md"
        assert p.exists(), f"missing skill {s}"
        text = p.read_text(encoding="utf-8")
        assert text.startswith("---\n"), f"{s}: missing frontmatter"
        fm = text.split("---", 2)[1]
        assert "name:" in fm and "description:" in fm, f"{s}: frontmatter incomplete"
        body = text.split("---", 2)[2]
        assert len(body) > 300, f"{s}: content too thin"


def test_agents_md_and_project_config_exist():
    assert (ROOT / "AGENTS.md").exists()
    cfg = (ROOT / ".opencode/opencode.json").read_text(encoding="utf-8")
    assert "AGENTS.md" in cfg and ".opencode/skills" in cfg
