"""
main.py — Ponto de entrada principal do OSINT Fusion.

Permite iniciar a aplicação em modo CLI ou Web (Servidor Local).
Nunca deve ser executado como root.
"""

import argparse
import asyncio
import logging
import sys

from core.database import close_db, init_db
from core.investigation_service import InvestigationService
from core.security import check_not_root, has_accepted_terms, save_consent
from core.tool_registry import get_registry


def setup_logging():
    """Configura o log básico."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.FileHandler("osint_fusion.log", encoding="utf-8"),
            # O console não exibe logs na CLI (atrapalha a interface Rich)
        ]
    )


def show_terms():
    """Exibe o aviso legal e exige confirmação."""
    from core.security import LEGAL_NOTICE
    print(LEGAL_NOTICE)
    print("\nVocê entende e aceita as responsabilidades descritas acima? (s/N): ", end="")
    try:
        resp = input().strip().lower()
        if resp in ('s', 'sim', 'y', 'yes'):
            save_consent()
            print("Termos aceitos. Bem-vindo ao OSINT Fusion!\n")
            import time
            time.sleep(1)
        else:
            print("Você deve aceitar os termos para utilizar a ferramenta.")
            sys.exit(1)
    except KeyboardInterrupt:
        sys.exit(1)


async def run_cli():
    """Executa a interface de linha de comando."""
    # Inicialização do banco e registro
    await init_db()
    registry = get_registry()
    service = InvestigationService(registry=registry)
    
    try:
        from cli.menu import start_cli
        await start_cli(service, registry)
    finally:
        # Encerramento seguro
        await service._runner.cancel_all()
        await close_db()


def run_web():
    """Executa a interface web."""
    from webapp.server import run_server
    # O servidor cuida do loop assíncrono (FastAPI/Uvicorn)
    run_server(host="127.0.0.1", port=8000)


def main():
    parser = argparse.ArgumentParser(description="OSINT Fusion — Hub centralizado de OSINT")
    parser.add_argument(
        "--web", action="store_true", help="Inicia a interface Web (servidor local na porta 8000)"
    )
    args = parser.parse_args()

    # Configuração inicial
    setup_logging()
    
    try:
        check_not_root()
    except Exception as e:
        print(e)
        sys.exit(1)

    if not has_accepted_terms():
        show_terms()

    if args.web:
        run_web()
    else:
        try:
            asyncio.run(run_cli())
        except KeyboardInterrupt:
            print("\n[!] Encerrando OSINT Fusion...")
            sys.exit(0)


if __name__ == "__main__":
    main()
