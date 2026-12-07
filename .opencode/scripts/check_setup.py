"""Valida sintaxe e invariantes locais de IA sem ler segredos ou usar a rede."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILLS = (
    "netneuro-django-api",
    "netneuro-nextjs",
    "netneuro-ui",
    "netneuro-testing",
    "netneuro-security",
    "netneuro-payments",
    "netneuro-crp-verification",
)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(f"FALHA: {message}")


def main() -> None:
    config = json.loads((ROOT / "opencode.json").read_text())
    browser = json.loads((ROOT / ".opencode/playwright.json").read_text())
    agents = (ROOT / "AGENTS.md").read_text()
    require((ROOT / "docs/ai-tooling.md").is_file(), "Falta documentação das ferramentas.")
    servers = config["mcp"]["servers"]
    require(set(servers) == {"context7", "shadcn", "playwright"}, "MCPs inesperados.")
    require(servers["shadcn"]["cwd"] == "frontend", "shadcn precisa iniciar no frontend.")
    for name in ("shadcn", "playwright"):
        command = servers[name]["command"]
        require("--yes" in command, f"{name}: npx pode aguardar entrada interativa.")
        require(not any("@latest" in argument for argument in command), "Versão não fixada.")
    require(browser["browser"]["isolated"] is True, "Navegador deve ser isolado.")
    require(browser["browser"]["launchOptions"]["chromiumSandbox"] is True, "Sandbox ausente.")
    require(browser["saveSession"] is False, "Não gravar sessões automaticamente.")
    require(browser["webmcp"] is False, "WebMCP deve ficar desabilitado.")
    require(browser["allowUnrestrictedFileAccess"] is False, "Acesso irrestrito a arquivos.")
    require(
        set(browser["network"]["allowedOrigins"])
        == {"http://localhost:*", "http://127.0.0.1:*"},
        "Origens do navegador devem ser locais.",
    )
    rules = config["permissions"]
    require(
        any(rule == {
            "action": "playwright_browser_run_code_unsafe", "resource": "*", "effect": "deny"
        } for rule in rules),
        "Execução arbitrária insegura do MCP deve ser negada.",
    )
    for skill in SKILLS:
        path = ROOT / ".opencode/skills" / skill / "SKILL.md"
        content = path.read_text()
        require(content.startswith("---\n"), f"Falta frontmatter em {skill}.")
        frontmatter = content.split("---", 2)[1]
        require(bool(re.search(r"^description: .+", frontmatter, re.M)), f"Sem descrição: {skill}.")
        require(skill in agents, f"Skill ausente em AGENTS.md: {skill}.")
    crp_reference = (
        ROOT / ".opencode/skills/netneuro-crp-verification/references/implementation.md"
    )
    require(crp_reference.is_file(), "Falta guia de implementação da skill de CRP.")
    print(f"OK: JSON, 3 MCPs, {len(SKILLS)} skills e guardrails locais. Não testa conexão ou navegador.")


if __name__ == "__main__":
    main()
