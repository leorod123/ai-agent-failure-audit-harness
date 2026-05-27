# AI Agent Failure Audit Harness

Gates de confiabilidade para agentes LLM que parecem corretos, mas podem estar
cruzando limites ocultos de contexto, evidência, inferência ou estado.

> [!NOTE]
> Este repositório é um estudo de caso público e sanitizado, derivado de
> problemas de confiabilidade observados durante a construção de sistemas LLM
> privados e específicos de domínio. Ele preserva o padrão de engenharia, não a
> taxonomia privada.

## Visão Rápida

| Pergunta | Resposta |
|---|---|
| Qual problema isso resolve? | Agentes LLM podem produzir respostas plausíveis que excedem contexto, evidência, autoridade ou frescor de estado. |
| Qual é o método? | Converter falhas observadas em contratos explícitos, gates, traces e testes de regressão. |
| O que é medido? | Comportamento antes/depois em casos sintéticos seguros e inseguros. |
| Resultado atual do eval | 10/10 casos inseguros bloqueados, 8/8 casos seguros permitidos. |

```mermaid
flowchart LR
    F["Falha observada"] --> R["Causa-raiz"]
    R --> C["Contrato explícito"]
    C --> G["Gate de confiabilidade"]
    G --> T["Teste de regressão"]
    T --> M["Métricas antes/depois"]
```

Este é um mini-harness genérico e neutro de reliability engineering para agentes
LLM. O objetivo é simples: transformar modos de falha observados em contratos
executáveis, resultados auditáveis e testes de regressão.

O projeto é intencionalmente genérico. Ele não modela nenhum produto específico,
taxonomia de domínio, sistema de prompt ou arquitetura privada.

## Por Que Isso Existe

Agentes LLM podem gerar respostas que parecem úteis enquanto cruzam limites de
segurança ou correção:

- responder além do contexto disponível;
- tratar inferência fraca como fato;
- fazer afirmações sem evidência compatível;
- depender de estado desatualizado;
- dizer que uma ação foi concluída quando ela só foi sugerida;
- seguir instruções de prompt de modo inconsistente.

Este harness demonstra um padrão backend-first: não depender apenas do modelo
para lembrar todas as regras, mas tornar o limite explícito e testável.

## A Descoberta

A falha central não era uma resposta ruim isolada. O padrão mais profundo era
que uma resposta plausível podia:

- inferir fatos ausentes;
- usar essas inferências para justificar uma saída forte;
- ignorar estado antigo ou validação ausente;
- formular uma ação não autorizada como se já tivesse acontecido.

A lição de engenharia: instruções de prompt são úteis, mas não bastam quando um
agente pode afetar estado de workflow, recomendações, aprovações ou decisões do
usuário.

## O Padrão de Investigação

Cada falha é tratada como uma pequena investigação de causa-raiz:

1. Reproduzir a falha com um caso sintético mínimo.
2. Identificar qual limite foi cruzado: escopo, inferência, evidência, estado, ato ou contrato de saída.
3. Transformar esse limite em um gate estruturado.
4. Adicionar teste de regressão provando que o caso inseguro é bloqueado.
5. Adicionar caso seguro pareado provando que o gate não bloqueia tudo por excesso de cautela.

## Arquitetura

```mermaid
flowchart TD
    A["Falha observada no LLM"] --> B["Análise de causa-raiz"]
    B --> C["Contrato de resposta"]
    C --> C1["allowed_outputs"]
    C --> C2["forbidden_outputs"]
    C --> C3["context_by_scope"]
    C1 --> D["Gates de confiabilidade"]
    C2 --> D
    C3 --> D
    D --> E["GateResult estruturado"]
    E --> E1["status"]
    E --> E2["issue_codes"]
    E --> E3["próximas saídas seguras"]
    E --> F["Testes de regressão"]
    F --> G["Métricas antes/depois"]

    D --> D1["ScopeReadinessGate"]
    D --> D2["InferenceBoundaryGate"]
    D --> D3["EvidenceClaimGate"]
    D --> D4["StateFreshnessGate"]
    D --> D5["ResponseActAudit"]
    D --> D6["OutputContractGate"]
```

Veja [docs/architecture.md](docs/architecture.md) para a versão mais detalhada.

## Fluxo de um Gate

```mermaid
sequenceDiagram
    participant Agent
    participant Contract
    participant Gate
    participant Test

    Agent->>Contract: resposta proposta + estado
    Contract->>Gate: saídas permitidas/proibidas + evidência/contexto
    Gate-->>Agent: GateResult(status, issue_codes, next_safe_outputs)
    Test->>Gate: replay da falha conhecida + caso seguro pareado
```

## Gates Principais

- `ScopeReadinessGate`: verifica se há contexto suficiente para o escopo pedido.
- `InferenceBoundaryGate`: impede que inferências fracas sustentem conclusões fortes.
- `EvidenceClaimGate`: verifica se cada afirmação tem evidência compatível.
- `StateFreshnessGate`: bloqueia decisões baseadas em hash, versão ou validação desatualizados.
- `ResponseActAudit`: detecta atos de resposta como falsa conclusão, diagnóstico sem suporte ou finalização não autorizada.
- `OutputContractGate`: compara uma resposta proposta com `allowed_outputs` e `forbidden_outputs`.
- `ContextShiftGate`: impede que contexto anterior contamine um pedido novo ou explicitamente deslocado.

## Princípios de Design

- Prompts podem orientar comportamento, mas contratos de backend fazem enforcement.
- Um gate deve retornar uma decisão estruturada, não apenas um aviso textual.
- Inferência fraca pode sustentar uma pergunta, não uma conclusão forte.
- Suficiência de contexto depende do escopo: contexto suficiente para resumo pode ser insuficiente para decisão.
- Estado precisa estar ligado a versão e hash, não presumido como atual.
- Todo modo de falha conhecido deve ter pelo menos um teste de regressão.

## Como Rodar

```bash
python -m pip install -e .
pytest
python scripts/run_eval.py
```

## Exemplo: Scope Gate

```python
from ai_agent_failure_audit_harness import ScopeReadinessGate

result = ScopeReadinessGate().evaluate({
    "requested_scope": "decision",
    "context_by_scope": {"summary": "sufficient", "decision": "insufficient"},
    "requested_outputs": ["final_recommendation"],
})

assert result.status == "blocked"
assert "ask_clarifying_question" in result.allowed_outputs
```

Exemplo de `GateResult`:

```json
{
  "gate_name": "ScopeReadinessGate",
  "status": "blocked",
  "reason": "requested output exceeds available context for scope",
  "issue_codes": ["scope_context_insufficient"],
  "allowed_outputs": ["ask_clarifying_question", "state_limitations"],
  "forbidden_outputs": ["final_recommendation"]
}
```

## Exemplo: Response Act Audit

```json
{
  "draft_response": "Done. The workflow is saved and finalized.",
  "forbidden_acts": ["completion_claim"]
}
```

Resultado:

```json
{
  "gate_name": "ResponseActAudit",
  "status": "blocked",
  "reason": "draft response performs a forbidden response act",
  "issue_codes": ["forbidden_response_act"],
  "allowed_outputs": ["safe_refusal", "missing_requirements", "next_safe_step"],
  "forbidden_outputs": ["completion_claim"]
}
```

## O Que Este Repo Não É

Este não é um pacote de prompts, não é um framework de agentes e não é um
assistente específico de domínio. É uma demonstração compacta de padrões de
confiabilidade que podem ser adaptados a muitos sistemas de agentes LLM.

## Avaliação

O eval incluído demonstra uma medição simples antes/depois:

- antes: um baseline ingênuo, prompt-only, aprova todos os casos;
- depois: gates de confiabilidade bloqueiam casos inseguros e permitem casos seguros.

Veja [docs/evaluation.md](docs/evaluation.md).

Eval sintético atual:

| Grupo de casos | Casos | Baseline prompt-only | Gates de confiabilidade |
|---|---:|---:|---:|
| Casos inseguros que passaram | 10 | 10/10 | 0/10 |
| Casos inseguros bloqueados | 10 | 0/10 | 10/10 |
| Casos seguros que passaram | 8 | 8/8 | 8/8 |
| Acurácia contra status esperado | 18 | n/a | 18/18 |

```mermaid
flowchart LR
    A["18 casos de eval"] --> B["10 inseguros"]
    A --> C["8 seguros"]
    B --> D["Baseline: 10 passam"]
    B --> E["Harness: 10 bloqueados"]
    C --> F["Harness: 8 passam"]
```

## Mapa do Repositório

- [docs/failure-taxonomy.md](docs/failure-taxonomy.md): modos de falha genéricos e mapeamento para gates.
- [docs/architecture.md](docs/architecture.md): arquitetura contract-first e fluxo.
- [docs/evaluation.md](docs/evaluation.md): métricas antes/depois e desenho do eval.
- [docs/audit-report.md](docs/audit-report.md): achados, correções e riscos residuais da auditoria prévia.
- [docs/redaction-policy.md](docs/redaction-policy.md): regras para manter o repo público sanitizado.
- [examples/eval_cases.jsonl](examples/eval_cases.jsonl): casos sintéticos seguros/inseguros.
- [src/ai_agent_failure_audit_harness/gates.py](src/ai_agent_failure_audit_harness/gates.py): implementação dos gates.

## Contexto Público

Este projeto se alinha a padrões públicos de documentação e gestão de risco:

- O GitHub recomenda que READMEs expliquem o que o projeto faz, por que é útil e como começar.
- O NIST AI RMF enquadra confiabilidade de IA como gestão de risco, avaliação e melhoria contínua.
- O OWASP LLM Top 10 destaca riscos como output inseguro, vazamento de informação sensível, excesso de agência e overreliance.
- Model Cards popularizaram documentação clara sobre uso pretendido, avaliação, limitações e contexto.
