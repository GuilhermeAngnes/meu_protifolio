"""
Gera os dados SIMULADOS usados nas análises do portfólio.

Todos os números são fictícios: a empresa "Sorrir Tech" (software de gestão
para clínicas odontológicas) não existe. A ideia é reproduzir padrões
realistas (sazonalidade, tendência, funil, churn por coorte, MRR por plano)
para demonstrar o raciocínio analítico sem expor dados reais de clientes.

Uso:
    python projetos/dados/gerar_dados.py

Saída: arquivos .js em projetos/dados/ (carregados direto pelas páginas,
sem necessidade de servidor).
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
rng = np.random.default_rng(SEED)
OUT = Path(__file__).parent

INICIO = "2024-01-01"
FIM = "2026-11-30"

# Sazonalidade mensal (jan..dez): clínicas planejam no início do ano,
# desaceleram no meio do ano e quase param em dezembro.
SAZONAL = np.array([1.18, 1.10, 1.12, 1.02, 1.00, 0.92, 0.84, 0.96, 1.04, 1.06, 0.98, 0.70])


def salvar(nome: str, obj) -> None:
    caminho = OUT / f"{nome}.js"
    conteudo = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    caminho.write_text(f"window.{nome.upper()} = {conteudo};\n", encoding="utf-8")
    print(f"gerado {caminho.name} ({caminho.stat().st_size / 1024:.1f} KB)")


# ---------------------------------------------------------------------------
# 1) Leads diários por canal + funil de conversão
# ---------------------------------------------------------------------------
def gerar_leads():
    dias = pd.date_range(INICIO, FIM, freq="D")
    canais = {
        # canal: (leads/dia base, taxas do funil lead->mql->demo->proposta->cliente)
        "Google Ads": (22, [0.55, 0.38, 0.52, 0.30]),
        "Orgânico": (16, [0.62, 0.42, 0.55, 0.34]),
        "Meta Ads": (18, [0.40, 0.28, 0.45, 0.24]),
        "Indicação": (6, [0.80, 0.62, 0.66, 0.48]),
        "Eventos": (4, [0.50, 0.35, 0.50, 0.30]),
    }
    t = (dias - dias[0]).days.values / 365.0
    linhas = []
    for canal, (base, _) in canais.items():
        tendencia = 1 + 0.11 * t  # ~11% de crescimento ao ano
        if canal == "Meta Ads":  # campanha pausada no 2º tri/2025, retomada depois
            tendencia = tendencia * np.where((dias >= "2025-04-01") & (dias < "2025-07-01"), 0.45, 1.0)
        if canal == "Orgânico":  # investimento em SEO começa a render em 2026
            tendencia = tendencia * np.where(dias >= "2026-01-01", 1.28, 1.0)
        semana = np.where(dias.dayofweek >= 5, 0.35, 1.0)
        mu = base * tendencia * SAZONAL[dias.month - 1] * semana
        # picos de eventos em março e setembro (feiras do setor)
        if canal == "Eventos":
            mu = mu * np.where(dias.month.isin([3, 9]) & (dias.day <= 10), 4.0, 1.0)
        qtd = rng.poisson(mu)
        linhas.append(pd.DataFrame({"data": dias, "canal": canal, "leads": qtd}))
    df = pd.concat(linhas)

    mensal = (
        df.assign(mes=df["data"].dt.strftime("%Y-%m"))
        .groupby(["mes", "canal"], as_index=False)["leads"].sum()
    )
    # funil mensal por canal (binomial em cascata)
    funil = []
    for _, r in mensal.iterrows():
        taxas = canais[r["canal"]][1]
        etapas = [int(r["leads"])]
        for taxa in taxas:
            # leve melhora de conversão após novo processo comercial (2026)
            ajuste = 1.08 if r["mes"] >= "2026-01" else 1.0
            etapas.append(int(rng.binomial(etapas[-1], min(taxa * ajuste, 0.95))))
        funil.append({"mes": r["mes"], "canal": r["canal"], "etapas": etapas})

    diario = df.groupby("data")["leads"].sum()
    salvar("leads", {
        "empresa": "Sorrir Tech (fictícia)",
        "canais": list(canais.keys()),
        "etapas": ["Lead", "MQL", "Demonstração", "Proposta", "Cliente"],
        "funil": funil,  # mês x canal
        "diario": {
            "inicio": INICIO,
            "valores": diario.astype(int).tolist(),
        },
    })


# ---------------------------------------------------------------------------
# 2) Retenção por coorte de clientes
# ---------------------------------------------------------------------------
def gerar_retencao():
    coortes = pd.period_range("2025-01", "2026-11", freq="M")
    ultimo = coortes[-1]
    resultado = []
    for c in coortes:
        novos = int(rng.normal(95, 12) * SAZONAL[c.month - 1])
        # novo onboarding assistido lançado em jul/2025: reduz churn inicial
        pos_onboarding = c >= pd.Period("2025-07", "M")
        churn_inicial = 0.075 if pos_onboarding else 0.14  # meses 1-3
        churn_base = 0.022 if pos_onboarding else 0.03  # demais meses
        ativos = novos
        curva = [100.0]
        idade_max = (ultimo - c).n
        for m in range(1, idade_max + 1):
            p = churn_inicial if m <= 3 else churn_base
            perdidos = rng.binomial(ativos, p)
            ativos -= perdidos
            curva.append(round(100 * ativos / novos, 1))
        resultado.append({"coorte": str(c), "novos": novos, "retencao": curva})

    motivos = [
        ["Preço / orçamento", 31], ["Dificuldade de uso", 24], ["Clínica fechou / vendida", 14],
        ["Migrou para concorrente", 12], ["Falta de funcionalidade", 11], ["Suporte", 8],
    ]
    salvar("retencao", {"empresa": "Sorrir Tech (fictícia)", "coortes": resultado, "motivos": motivos,
                        "marco": {"mes": "2025-07", "descricao": "Novo onboarding assistido"}})


# ---------------------------------------------------------------------------
# 3) Receita recorrente (MRR) por plano + movimentações
# ---------------------------------------------------------------------------
def gerar_receita():
    meses = pd.period_range("2025-01", "2026-11", freq="M")
    planos = {"Essencial": 189.0, "Profissional": 349.0, "Clínica+": 690.0}
    ordem = list(planos)
    clientes = {"Essencial": 820, "Profissional": 540, "Clínica+": 160}
    mix = {"Essencial": 0.42, "Profissional": 0.40, "Clínica+": 0.18}
    mrr_mes, mov = [], []
    for i, m in enumerate(meses):
        novo = exp = contr = churn = 0.0
        pos = m >= pd.Period("2025-07", "M")  # efeito do novo onboarding
        delta = {p: 0 for p in planos}
        for j, plano in enumerate(ordem):
            n0, preco = clientes[plano], planos[plano]
            entradas = int(rng.normal(95, 10) * SAZONAL[m.month - 1] * mix[plano] * (1 + 0.01 * i))
            taxa_churn = (0.019 if pos else 0.028) * (1.3 if plano == "Essencial" else 0.8)
            saidas = int(rng.binomial(n0, taxa_churn))
            delta[plano] += entradas - saidas
            novo += entradas * preco
            churn += saidas * preco
            if j < len(ordem) - 1:  # upgrade para o plano seguinte
                up = int(rng.binomial(n0, 0.012))
                delta[plano] -= up
                delta[ordem[j + 1]] += up
                exp += up * (planos[ordem[j + 1]] - preco)
            if j > 0:  # downgrade para o plano anterior
                down = int(rng.binomial(n0, 0.004))
                delta[plano] -= down
                delta[ordem[j - 1]] += down
                contr += down * (preco - planos[ordem[j - 1]])
        for p in planos:
            clientes[p] += delta[p]
        linha = {"mes": str(m)}
        linha.update({p: round(clientes[p] * planos[p], 2) for p in planos})
        linha["clientes"] = dict(clientes)
        mrr_mes.append(linha)
        mov.append({"mes": str(m), "novo": round(novo), "expansao": round(exp),
                    "contracao": -round(contr), "churn": -round(churn)})

    regioes = [["Sudeste", 46.0], ["Sul", 24.5], ["Nordeste", 14.5], ["Centro-Oeste", 10.0], ["Norte", 5.0]]
    salvar("receita", {"empresa": "Sorrir Tech (fictícia)", "planos": ordem, "precos": planos,
                       "mrr": mrr_mes, "movimentos": mov, "regioes": regioes})


if __name__ == "__main__":
    gerar_leads()
    gerar_retencao()
    gerar_receita()
