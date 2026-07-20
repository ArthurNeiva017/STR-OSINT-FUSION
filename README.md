# OSINT Fusion

O **OSINT Fusion** é um hub centralizado para ferramentas de Open Source Intelligence (OSINT), focado em centralizar e normalizar execuções em um único ambiente seguro. Construído para rodar em **Kali Linux**, ele suporta investigação de e-mails, usernames e domínios por meio de duas interfaces integradas (CLI e Web) operando sobre a mesma base de dados.

## Funcionalidades

- **Múltiplas Interfaces:** Interface de linha de comando elegante (com Rich e Questionary) e uma interface Web moderna (FastAPI + Bootstrap 5).
- **Sem Modificação de Fontes:** Atua como um orquestrador executando ferramentas instaladas via subprocessos seguros, sem alterar seu código.
- **Segurança First:** Nega execução como Root por padrão, bloqueia injeção de comandos (sem `shell=True`) e mitiga *path traversal*.
- **Normalização de Dados:** Transforma CSVs, JSONs e stdout puros em relatórios unificados no formato interno.
- **Geração de PDF:** Relatórios automatizados consolidados (requer `reportlab`).

## Ferramentas Integradas (Adaptadores Disponíveis)

O OSINT Fusion já acompanha módulos de integração para:
1. **Sherlock:** Busca de usernames.
2. **Maigret:** Busca avançada de usernames.
3. **Holehe:** Verificação de contas vinculadas a um e-mail.
4. **theHarvester:** Coleta de e-mails, domínios e IPs (foco em domínios).
5. **Subfinder:** Descoberta passiva de subdomínios.
6. **MailAccess:** Investigação detalhada de e-mails (JSONL output).
7. **Mr.Holmes:** Adaptador presente, mas **não-automatizável** (lança exceção controlada informando que a ferramenta usa menu interativo).

*Nota: O OSINT Fusion **não** instala as ferramentas automaticamente. Você deve ter as ferramentas instaladas no sistema e garantir que os executáveis estão no `$PATH`.*

## Instalação

1. Clone o repositório:
```bash
git clone https://github.com/seu-usuario/osint-fusion.git
cd osint-fusion
```

2. Crie e ative um ambiente virtual:
```bash
python3 -m venv venv
source venv/bin/activate
```

3. Instale as dependências principais do projeto:
```bash
pip install -r requirements.txt
```

4. Configure chaves de API (opcional):
Copie `config/api_keys.example.yaml` para `config/api_keys.yaml` e insira suas chaves para ferramentas que as suportam (MailAccess, theHarvester, etc.).

## Utilização

> **Aviso:** Na primeira execução, será exibido o aviso legal e você deverá aceitar os termos de uso. O uso indevido pode constituir crime.

### Interface de Linha de Comando (CLI)

Inicie o menu interativo:
```bash
python main.py
```

Na CLI, você pode:
- Gerenciar ferramentas (ativar/desativar e ver instruções de instalação)
- Iniciar uma nova investigação selecionando ferramentas disponíveis
- Ver o dashboard e histórico
- Gerar relatórios em PDF

### Interface Web (FastAPI)

Para iniciar o servidor web local na porta 8000 (127.0.0.1):
```bash
python main.py --web
```
O navegador será aberto automaticamente em `http://127.0.0.1:8000`.

## Estrutura de Diretórios

- `cli/`: Menu do terminal e telas (Rich/Questionary).
- `config/`: Arquivos de configuração, definições de ferramentas (`tools.json`).
- `core/`: Núcleo (BD assíncrono SQLAlchemy, segurança, ToolRunner, ORM).
- `data/`: Armazenamento do banco de dados SQLite.
- `modules/`: Adaptadores para as ferramentas (BaseTool).
- `results/`: Diretório base para outputs brutos, normalizados e logs.
- `webapp/`: Rotas FastAPI, templates Jinja2 e arquivos estáticos JS/CSS.
- `main.py`: Ponto de entrada do sistema.

## Aviso Legal

O OSINT Fusion deve ser utilizado apenas em investigações autorizadas e acadêmicas utilizando fontes públicas. O usuário é o único responsável por suas ações.

## Licença

Este projeto é distribuído sob a licença GPL-3.0. Veja o arquivo [LICENSE](LICENSE) para detalhes.
