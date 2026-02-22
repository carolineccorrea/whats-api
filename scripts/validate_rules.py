#!/usr/bin/env python3
"""
Observer — Validador de Conflitos entre Rules & Skills.

Analisa os arquivos de rules/skills (.mdc e .md) e o manifest.yml
para detectar:
  1. Conflitos de ownership (mesmo tópico com 2+ owners)
  2. Duplicação de conteúdo (mesmo assunto detalhado em 2+ arquivos)
  3. Rules/skills não registradas no manifesto
  4. Dessincronia entre .cursor/ e .github/
  5. Cross-references quebradas

Uso:
    python scripts/validate_rules.py
    python scripts/validate_rules.py --verbose
    python scripts/validate_rules.py --fix-sync   # sincroniza .cursor → .github
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

import yaml

# ─── Configuração ────────────────────────────────────────────────────────────

ROOT = Path(__file__).resolve().parent.parent
CURSOR_DIR = ROOT / ".cursor"
GITHUB_DIR = ROOT / ".github"
MANIFEST_CURSOR = CURSOR_DIR / "manifest.yml"
MANIFEST_GITHUB = GITHUB_DIR / "manifest.yml"

# Palavras-chave que indicam conteúdo detalhado (não mera referência)
DETAIL_MARKERS = [
    r"^- ",          # bullets com instruções
    r"^  - ",        # sub-bullets
    r"implemente",   # verbos imperativos
    r"use ",
    r"defina",
    r"configure",
    r"garanta",
    r"valide",
    r"proteja",
    r"registre",
]

# Padrão para detectar cross-references: → Ver ..., → Para ...
XREF_PATTERN = re.compile(r"→\s+(Ver|Para)\s+.+\*\*(\w[\w-]+)\*\*", re.IGNORECASE)

# Padrão para detectar headers de seção
SECTION_PATTERN = re.compile(r"^##\s+(.+)$", re.MULTILINE)


class Colors:
    """ANSI color codes."""

    RED = "\033[91m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    CYAN = "\033[96m"
    BOLD = "\033[1m"
    END = "\033[0m"


def c(text: str, color: str) -> str:
    return f"{color}{text}{Colors.END}"


# ─── Carregamento ────────────────────────────────────────────────────────────


def load_manifest(path: Path) -> dict:
    """Carrega e valida o manifest.yml."""
    if not path.exists():
        print(c(f"✗ Manifesto não encontrado: {path}", Colors.RED))
        sys.exit(1)
    with open(path) as f:
        return yaml.safe_load(f)


def load_rule_files(base_dir: Path, ext: str) -> dict[str, str]:
    """Carrega todos os arquivos de rules/skills com a extensão dada."""
    files = {}
    for subdir in ["rules", "skills"]:
        d = base_dir / subdir
        if d.exists():
            for f in sorted(d.glob(f"*{ext}")):
                key = f"{subdir}/{f.stem}"
                files[key] = f.read_text(encoding="utf-8")
    return files


def extract_sections(content: str) -> list[str]:
    """Extrai nomes de seções (## headers) de um arquivo."""
    return SECTION_PATTERN.findall(content)


def extract_xrefs(content: str) -> list[str]:
    """Extrai nomes de rules/skills referenciadas via cross-reference."""
    return [m.group(2) for m in XREF_PATTERN.finditer(content)]


def strip_frontmatter(content: str) -> str:
    """Remove YAML frontmatter de arquivos .mdc."""
    if content.startswith("---"):
        parts = content.split("---", 2)
        if len(parts) >= 3:
            return parts[2].strip()
    return content.strip()


# ─── Validações ──────────────────────────────────────────────────────────────


def validate_manifest_registry(
    manifest: dict, cursor_files: dict[str, str], verbose: bool
) -> list[str]:
    """Verifica se todos os arquivos estão registrados no manifesto."""
    errors = []
    registered: set[str] = set()

    for section in ["rules", "skills"]:
        entries = manifest.get(section, {})
        if entries:
            for name, info in entries.items():
                file_ref = info.get("file", "")
                registered.add(file_ref.replace(".mdc", "").replace(".md", ""))

    for key in cursor_files:
        # key = "rules/architecture" ou "skills/error-handling"
        if key not in registered:
            errors.append(f"Arquivo '{key}' NÃO está registrado no manifest.yml")

    if verbose and not errors:
        print(c("  ✓ Todos os arquivos estão registrados no manifesto", Colors.GREEN))

    return errors


def validate_ownership_conflicts(manifest: dict, verbose: bool) -> list[str]:
    """Verifica se algum tópico tem mais de um owner."""
    errors = []
    topic_owners: dict[str, list[str]] = {}

    for section in ["rules", "skills"]:
        entries = manifest.get(section, {})
        if entries:
            for name, info in entries.items():
                for topic in info.get("topics", []):
                    topic_owners.setdefault(topic, []).append(name)

    for topic, owners in topic_owners.items():
        if len(owners) > 1:
            errors.append(
                f"Tópico '{topic}' tem múltiplos owners: {', '.join(owners)}"
            )

    if verbose and not errors:
        print(c("  ✓ Nenhum conflito de ownership detectado", Colors.GREEN))

    return errors


def validate_content_duplication(
    cursor_files: dict[str, str], verbose: bool
) -> list[str]:
    """Detecta seções com conteúdo similar em múltiplos arquivos."""
    warnings = []
    section_locations: dict[str, list[str]] = {}

    for key, content in cursor_files.items():
        body = strip_frontmatter(content)
        sections = extract_sections(body)
        for section in sections:
            # Normaliza nome da seção para comparação
            normalized = section.lower().strip()
            # Ignora seções de metadata/header
            if any(
                skip in normalized
                for skip in ["domínio", "owner", "manifesto", "contexto do projeto"]
            ):
                continue
            section_locations.setdefault(normalized, []).append(key)

    for section, locations in section_locations.items():
        if len(locations) > 1:
            # Verifica se são apenas referências (→) ou conteúdo detalhado
            detailed_in = []
            for loc in locations:
                body = strip_frontmatter(cursor_files[loc])
                # Encontra a seção no corpo e verifica se tem conteúdo detalhado
                # vs apenas cross-reference
                section_re = re.compile(
                    rf"^##\s+{re.escape(section)}.*?\n(.*?)(?=^##|\Z)",
                    re.MULTILINE | re.DOTALL | re.IGNORECASE,
                )
                match = section_re.search(body)
                if match:
                    section_content = match.group(1)
                    has_xref = "→" in section_content
                    bullet_count = section_content.count("\n- ")
                    # Se tem mais de 2 bullets e NÃO é só xref, é conteúdo detalhado
                    if bullet_count > 2 and not (has_xref and bullet_count <= 3):
                        detailed_in.append(loc)

            if len(detailed_in) > 1:
                warnings.append(
                    f"Seção '{section}' tem conteúdo DETALHADO em múltiplos "
                    f"arquivos: {', '.join(detailed_in)}"
                )

    if verbose and not warnings:
        print(c("  ✓ Nenhuma duplicação de conteúdo detectada", Colors.GREEN))

    return warnings


def validate_xref_integrity(cursor_files: dict[str, str], verbose: bool) -> list[str]:
    """Verifica se cross-references apontam para rules/skills que existem."""
    errors = []
    known_names = set()

    for key in cursor_files:
        # Extrai o nome base: "rules/architecture" → "architecture"
        known_names.add(key.split("/")[-1])

    for key, content in cursor_files.items():
        body = strip_frontmatter(content)
        xrefs = extract_xrefs(body)
        for ref in xrefs:
            if ref not in known_names:
                errors.append(
                    f"Cross-reference quebrada em '{key}': "
                    f"referência a '{ref}' que não existe"
                )

    if verbose and not errors:
        print(c("  ✓ Todas as cross-references estão válidas", Colors.GREEN))

    return errors


def validate_sync(
    cursor_files: dict[str, str], github_files: dict[str, str], verbose: bool
) -> list[str]:
    """Verifica sincronia entre .cursor/ e .github/."""
    errors = []

    cursor_keys = set(cursor_files.keys())
    github_keys = set(github_files.keys())

    # Arquivos em .cursor que não existem em .github
    missing_in_github = cursor_keys - github_keys
    for key in missing_in_github:
        errors.append(f"Arquivo '{key}' existe em .cursor/ mas NÃO em .github/")

    # Arquivos em .github que não existem em .cursor
    extra_in_github = github_keys - cursor_keys
    for key in extra_in_github:
        errors.append(f"Arquivo '{key}' existe em .github/ mas NÃO em .cursor/")

    # Conteúdo divergente
    for key in cursor_keys & github_keys:
        cursor_body = strip_frontmatter(cursor_files[key])
        github_body = github_files[key].strip()
        if cursor_body != github_body:
            errors.append(f"Conteúdo DIVERGENTE entre .cursor/ e .github/ em '{key}'")

    if verbose and not errors:
        print(c("  ✓ .cursor/ e .github/ estão sincronizados", Colors.GREEN))

    return errors


# ─── Sincronização ───────────────────────────────────────────────────────────


def sync_cursor_to_github() -> None:
    """Sincroniza conteúdo de .cursor/ → .github/ (stripping frontmatter)."""
    cursor_files = load_rule_files(CURSOR_DIR, ".mdc")
    synced = 0

    for key, content in cursor_files.items():
        body = strip_frontmatter(content)
        subdir, name = key.split("/")
        target_dir = GITHUB_DIR / subdir
        target_dir.mkdir(parents=True, exist_ok=True)
        target = target_dir / f"{name}.md"
        target.write_text(body + "\n", encoding="utf-8")
        synced += 1

    # Sincronizar manifest.yml
    if MANIFEST_CURSOR.exists():
        shutil.copy2(MANIFEST_CURSOR, MANIFEST_GITHUB)
        synced += 1

    print(c(f"  ✓ {synced} arquivo(s) sincronizado(s) .cursor/ → .github/", Colors.GREEN))


# ─── Main ────────────────────────────────────────────────────────────────────


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Observer — Validador de conflitos entre rules & skills"
    )
    parser.add_argument(
        "--verbose", "-v", action="store_true", help="Mostra detalhes de cada validação"
    )
    parser.add_argument(
        "--fix-sync",
        action="store_true",
        help="Sincroniza .cursor/ → .github/ automaticamente",
    )
    args = parser.parse_args()

    print(c("\n🔍 OBSERVER — Validação de Rules & Skills\n", Colors.BOLD + Colors.CYAN))

    if args.fix_sync:
        print(c("→ Sincronizando .cursor/ → .github/...", Colors.BLUE))
        sync_cursor_to_github()
        print()

    # Carregar dados
    manifest = load_manifest(MANIFEST_CURSOR)
    cursor_files = load_rule_files(CURSOR_DIR, ".mdc")
    github_files = load_rule_files(GITHUB_DIR, ".md")

    all_errors: list[str] = []
    all_warnings: list[str] = []

    # 1. Registro no manifesto
    print(c("1. Verificando registro no manifesto...", Colors.BLUE))
    all_errors.extend(validate_manifest_registry(manifest, cursor_files, args.verbose))

    # 2. Conflitos de ownership
    print(c("2. Verificando conflitos de ownership...", Colors.BLUE))
    all_errors.extend(validate_ownership_conflicts(manifest, args.verbose))

    # 3. Duplicação de conteúdo
    print(c("3. Verificando duplicação de conteúdo...", Colors.BLUE))
    all_warnings.extend(validate_content_duplication(cursor_files, args.verbose))

    # 4. Integridade de cross-references
    print(c("4. Verificando cross-references...", Colors.BLUE))
    all_errors.extend(validate_xref_integrity(cursor_files, args.verbose))

    # 5. Sincronia .cursor/ ↔ .github/
    print(c("5. Verificando sincronia .cursor/ ↔ .github/...", Colors.BLUE))
    all_errors.extend(validate_sync(cursor_files, github_files, args.verbose))

    # ─── Relatório ──────────────────────────────────────────────────────────
    print(c("\n─── RELATÓRIO ───", Colors.BOLD))

    if all_errors:
        print(c(f"\n✗ {len(all_errors)} ERRO(S) encontrado(s):", Colors.RED + Colors.BOLD))
        for e in all_errors:
            print(c(f"  ✗ {e}", Colors.RED))

    if all_warnings:
        print(
            c(
                f"\n⚠ {len(all_warnings)} AVISO(S) encontrado(s):",
                Colors.YELLOW + Colors.BOLD,
            )
        )
        for w in all_warnings:
            print(c(f"  ⚠ {w}", Colors.YELLOW))

    if not all_errors and not all_warnings:
        print(c("\n✓ Todas as validações passaram! Nenhum conflito detectado.", Colors.GREEN + Colors.BOLD))

    # Exit code
    total = len(all_errors)
    if total > 0:
        print(c(f"\nUse '--fix-sync' para corrigir dessincronia .cursor/ ↔ .github/", Colors.CYAN))
    print()
    sys.exit(1 if all_errors else 0)


if __name__ == "__main__":
    main()
