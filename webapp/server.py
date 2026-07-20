"""
webapp/server.py — Inicialização do Uvicorn e abertura do navegador.
"""

import threading
import time
import webbrowser

import uvicorn


def _open_browser(url: str):
    """Aguarda um momento e abre o navegador."""
    time.sleep(1.5)
    webbrowser.open(url)


def run_server(host: str = "127.0.0.1", port: int = 8000):
    """
    Inicia o servidor Uvicorn e abre a aplicação no navegador.
    Obrigatório usar 127.0.0.1 por questões de segurança.
    """
    if host != "127.0.0.1":
        print("[!] ATENÇÃO: O OSINT Fusion foi projetado para rodar apenas localmente.")
        print("[!] Forçando o host para 127.0.0.1 por segurança.")
        host = "127.0.0.1"

    url = f"http://{host}:{port}"
    print(f"\n[+] Iniciando OSINT Fusion Web...")
    print(f"[+] Servidor disponível em {url}")
    print("[+] Abrindo navegador...")
    print("[!] Pressione Ctrl+C no terminal para encerrar.\n")

    threading.Thread(target=_open_browser, args=(url,), daemon=True).start()

    uvicorn.run(
        "webapp.app:app",
        host=host,
        port=port,
        log_level="warning",
        reload=False
    )
