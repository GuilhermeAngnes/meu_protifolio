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


# ---------------------------------------------------------------------------
# 4) Impacto da NFS-e no Portal Nacional (original em Power BI)
# ---------------------------------------------------------------------------
UFS = [("SP", 30), ("SC", 14), ("PR", 11), ("RS", 10), ("MG", 9), ("RJ", 7), ("GO", 5),
       ("BA", 4), ("DF", 3), ("PE", 3), ("ES", 2), ("MT", 2)]
CIDADES = [("São Paulo", "SP", 9), ("Curitiba", "PR", 5), ("Florianópolis", "SC", 4), ("Porto Alegre", "RS", 4),
           ("Belo Horizonte", "MG", 4), ("Campinas", "SP", 3), ("Joinville", "SC", 3), ("Rio de Janeiro", "RJ", 3),
           ("Goiânia", "GO", 3), ("Blumenau", "SC", 2), ("Londrina", "PR", 2), ("Brasília", "DF", 2)]


def gerar_nfse():
    meses = pd.period_range("2026-01", "2026-11", freq="M")
    # adoção cresce rápido no 1º trimestre (obrigatoriedade) e estabiliza
    curva = np.array([0.35, 0.62, 0.85, 0.92, 0.96, 1.0, 1.02, 1.05, 1.07, 1.08, 1.10])
    mensal, acum = [], 0
    pac = [int(rng.normal(420, 30) * (1.6 if m.month <= 3 else 1.0) * c) for m, c in zip(meses, curva)]
    for i, (m, pacotes) in enumerate(zip(meses, pac)):
        acum += pacotes
        compradas = int(pacotes * 50 * rng.normal(1.0, 0.03))
        uso = min(0.55 + 0.04 * i, 0.93) * rng.normal(1, .03)  # % das notas do mês efetivamente emitidas
        emitidas = int(compradas * uso)
        emitiram = int(1450 * acum / sum(pac) * rng.normal(0.82, 0.02))
        mensal.append({"mes": str(m), "pacotes": pacotes, "compradas": compradas,
                       "emitidas": emitidas, "clinicas_emitiram": emitiram})
    tot_p = sum(x["pacotes"] for x in mensal)
    tot_e = sum(x["emitidas"] for x in mensal)
    tot_c = sum(x["compradas"] for x in mensal)
    peso = np.array([w for _, w in UFS], dtype=float)
    peso = peso / peso.sum()
    por_uf = []
    for (uf, _), w in zip(UFS, peso):
        uso = rng.normal(1.0, 0.09)  # algumas UFs usam mais o que compram
        por_uf.append({"uf": uf, "clinicas": int(1450 * w * rng.normal(1, .05)), "pacotes": int(tot_p * w),
                       "compradas": int(tot_c * w), "emitidas": int(tot_e * w * uso)})
    peso_c = np.array([w for *_, w in CIDADES], dtype=float) / 100
    por_cidade = [{"cidade": c, "uf": uf, "clinicas": int(1450 * w * rng.normal(1, .08)),
                   "pacotes": int(tot_p * w), "emitidas": int(tot_e * w * rng.normal(1, .08))}
                  for (c, uf, _), w in zip(CIDADES, peso_c)]
    salvar("nfse", {"mensal": mensal, "uf": por_uf, "cidades": por_cidade,
                    "clinicas_compraram": 1450, "clinicas_emitiram_total": mensal[-1]["clinicas_emitiram"]})


# ---------------------------------------------------------------------------
# 5) Recebimentos e meios de pagamento (original em Power BI)
# ---------------------------------------------------------------------------
FORMAS = ["Pix", "Cartão de crédito", "Boleto", "Cartão de débito", "Dinheiro", "Transferência"]


def gerar_recebimentos():
    meses = pd.period_range("2025-01", "2026-11", freq="M")
    base = 8200
    mensal = []
    adesao = 0.06  # % das clínicas que recebem pela fintech própria
    for i, m in enumerate(meses):
        base = int(base * rng.normal(1.006, 0.002))
        adesao = min(adesao + rng.normal(0.008, 0.002), 0.45)
        com_receb = int(base * rng.normal(0.71, 0.01))
        fintech = int(com_receb * adesao)
        tpn = int(com_receb * rng.normal(118, 4) * SAZONAL[m.month - 1])
        ticket = rng.normal(310, 8)
        tpv = tpn * ticket
        share_fintech = adesao * 1.35  # quem adere concentra mais recebimentos
        tpn_f = int(tpn * share_fintech)
        tpv_f = tpn_f * rng.normal(355, 10)
        # churn financeiro: clínicas que receberam pela fintech no mês anterior e não neste
        churn = int(fintech * rng.normal(0.045, 0.006)) if i else 0
        mensal.append({"mes": str(m), "base": base, "clinicas_receb": com_receb, "clinicas_fintech": fintech,
                       "tpn": tpn, "tpv": round(tpv), "tpn_fintech": tpn_f, "tpv_fintech": round(tpv_f),
                       "churn_fintech": churn})
    # distribuição por forma de pagamento (últimos 12 meses)
    formas = []
    mix = {"Pix": (0.38, 0.62), "Cartão de crédito": (0.27, 0.55), "Boleto": (0.12, 0.70),
           "Cartão de débito": (0.10, 0.40), "Dinheiro": (0.09, 0.0), "Transferência": (0.04, 0.0)}
    tpn12 = sum(x["tpn"] for x in mensal[-12:])
    for f, (share, via_f) in mix.items():
        q = int(tpn12 * share)
        ticket = {"Pix": 240, "Cartão de crédito": 520, "Boleto": 410, "Cartão de débito": 190,
                  "Dinheiro": 150, "Transferência": 680}[f]
        formas.append({"forma": f, "qtd": q, "valor": round(q * ticket), "pct_fintech": via_f})
    salvar("recebimentos", {"mensal": mensal, "formas": formas})


# ---------------------------------------------------------------------------
# 6) OKR de emissão de cobranças integradas (original em Power BI)
# ---------------------------------------------------------------------------
def gerar_cobrancas():
    meses = pd.period_range("2026-03", "2026-11", freq="M")  # lançamento em mar/2026
    meta = 1200  # OKR: clínicas emitindo cobranças por mês até dez/2026
    mensal, ativas = [], 0
    for i, m in enumerate(meses):
        ativas = int(ativas * 0.9 + rng.normal(210, 25) * (1.25 if i < 2 else 1))
        cobr = int(ativas * rng.normal(14, 1))
        mensal.append({"mes": str(m), "clinicas": ativas, "cobrancas": cobr,
                       "valor": round(cobr * rng.normal(385, 12))})
    formas = [["Pix", .46, 290], ["Boleto", .33, 470], ["Link de cartão", .21, 520]]
    planos = [["Essencial", .28, 330], ["Profissional", .45, 390], ["Clínica+", .27, 455]]
    tot = sum(x["cobrancas"] for x in mensal)
    salvar("cobrancas", {
        "meta": meta, "mensal": mensal,
        "formas": [{"nome": n, "cobrancas": int(tot * s), "valor": round(tot * s * t)} for n, s, t in formas],
        "planos": [{"nome": n, "cobrancas": int(tot * s), "valor": round(tot * s * t)} for n, s, t in planos],
        # clínicas assinantes há mais de 7 dias com menos de 2 cobranças: lista para o time de CS
        "risco": [{"clinica": f"Clínica #{int(rng.integers(1000, 9999))}", "plano": str(rng.choice(["Essencial", "Profissional", "Clínica+"], p=[.5, .35, .15])),
                   "dias": int(rng.integers(8, 75)), "cobrancas": int(rng.integers(0, 2))} for _ in range(14)],
    })


# ---------------------------------------------------------------------------
# 7) Painel financeiro: configuração fiscal (artefato feito com Claude Code)
# ---------------------------------------------------------------------------
def gerar_fiscal():
    meses = pd.period_range("2026-05", "2026-12", freq="M")
    planos = {"Essencial": .45, "Profissional": .38, "Clínica+": .17}
    dados = {}
    for p, w in planos.items():
        linhas = []
        for i, m in enumerate(meses):
            parcial = 0.33 if str(m) == "2026-12" else 1.0  # mês em andamento
            acesso = int(rng.normal(3100, 150) * w * parcial * (1 + 0.04 * i))
            comecou = int(acesso * rng.normal(0.16, 0.015))
            concluiu = int(comecou * rng.normal(0.17 + 0.012 * i, 0.02))
            emitiram = int(rng.normal(420 + 40 * i, 20) * w * parcial)
            notas = int(emitiram * rng.normal(30, 2))
            linhas.append({"mes": str(m), "acessou": acesso, "comecou": comecou, "concluiu": concluiu,
                           "clinicas_emitiram": emitiram, "notas": notas, "canceladas": int(notas * rng.normal(.012, .003))})
        dados[p] = linhas
    checagens = [
        {"nome": "Soma por plano = total geral", "ok": True},
        {"nome": "Nenhuma nota com data futura", "ok": True},
        {"nome": "Clínicas que concluíram ≤ clínicas que começaram", "ok": True},
        {"nome": "Atraso na carga de notas canceladas (> 24h)", "ok": False},
        {"nome": "Chaves de clínica sem duplicidade", "ok": True},
    ]
    salvar("fiscal", {"planos": list(planos), "dados": dados, "checagens": checagens,
                      "atualizado": "10/12/2026 09:07"})


if __name__ == "__main__":
    gerar_leads()
    gerar_retencao()
    gerar_receita()
    gerar_nfse()
    gerar_recebimentos()
    gerar_cobrancas()
    gerar_fiscal()
