# Agente Autônomo Local

Um agente autônomo local, seguro e que aprende com o uso — em Python,
**só biblioteca padrão**.

O agente planeja uma meta, executa passo a passo, se avalia e aprende
com o resultado — sem enviar dados para lugar nenhum, sem rodar comandos
de shell e sem agir sem aprovação humana em nada que altere o estado.

```
propor -> aprovação humana (ações que alteram) -> executar
      -> avaliar -> aprender -> auditar (cadeia HMAC)
```

## Por que ele se destaca

- **Auto-melhoria com segurança** — cada execução termina com uma
  autoavaliação e uma lição guardada na memória persistente. O agente
  nunca reescreve o próprio código.
- **Portão de aprovação humana** — ações de leitura rodam livres; tudo
  que muda o estado precisa de um "sim" explícito.
- **Auditoria à prova de adulteração** — cada ação entra numa cadeia
  HMAC-SHA256. Alterar uma entrada quebra a cadeia.
- **Falha fechada** — falha de auditoria ou de aprovação para a execução.
- **100% local** — sem rede, sem chaves de API, sem telemetria, sem shell.

## Início rápido

```bash
git clone https://github.com/Sampaio12/autonomous-local-agent.git
cd autonomous-local-agent

python -m agent skills
python -m agent run "show system info. count lines in README.md"
python -m agent run "save note: revisar o log de auditoria semanalmente"
python -m agent audit
python -m agent memory
python -m agent demo
```

Chave HMAC durável para o log de auditoria (opcional):

```bash
export ALA_HMAC_KEY=$(python -c "import os; print(os.urandom(32).hex())")
```

## Habilidades

| Habilidade | Tipo | O que faz |
|---|---|---|
| `system_info` | só leitura | Informações do sistema local |
| `list_directory` | só leitura | Lista um diretório |
| `count_lines` | só leitura | Conta linhas/caracteres de um arquivo |
| `summarize_file` | só leitura | Prévia e resumo de um arquivo de texto |
| `echo` | só leitura | Repete o texto |
| `save_note` | **altera estado** | Salva uma nota (precisa de aprovação) |

## Testes

```bash
python -m unittest discover -s tests -v
```

## Segurança

Ver [SECURITY.md](SECURITY.md). Projeto defensivo por design.

## Licença

MIT — Marcelo Sampaio. Ver [LICENSE](LICENSE).
