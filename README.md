# Portfólio — Guilherme Angnes, Analista de Dados

Site estático (HTML, CSS e JavaScript puro), pronto para GitHub Pages.

## Estrutura

| Caminho | Conteúdo |
|---|---|
| `index.html` | Página inicial: sobre, habilidades, projetos, processo e contato |
| `assets/portfolio.css` | Estilos compartilhados |
| `images/foto_perfil.jpg` | Foto de perfil (versão menor em `foto_perfil_sm.jpg`) |
| `projetos/analise-leads.html` | Estudo de caso: comparação de leads (mês × mês, ano × ano, dia × dia) e funil por canal |
| `projetos/analise-retencao.html` | Estudo de caso: retenção de clientes por coorte |
| `projetos/analise-receita.html` | Estudo de caso: receita recorrente (MRR) e suas movimentações |
| `projetos/analise-nfse.html` | Estudo de caso (Power BI): impacto da NFS-e no Portal Nacional |
| `projetos/analise-recebimentos.html` | Estudo de caso (Power BI): recebimentos e meios de pagamento |
| `projetos/analise-cobrancas.html` | Estudo de caso (Power BI): OKR de emissão de cobranças |
| `projetos/painel-financeiro.html` | Painel web criado com Claude Code: configuração fiscal |
| `projetos/assets/` | Chart.js 4.4.1 (local), utilitários e estilos dos painéis |
| `projetos/dados/gerar_dados.py` | Script Python que gera os dados simulados (`*.js`) |

## Dados

Os números dos estudos de caso são **simulados** e a empresa “Sorrir Tech” é fictícia,
para preservar a confidencialidade dos dados reais. Para regerar:

```bash
pip install pandas numpy
python projetos/dados/gerar_dados.py
```

## Como adicionar uma nova análise

1. Copie uma página de `projetos/` como modelo.
2. Gere ou exporte os dados para `projetos/dados/<nome>.js` (`window.NOME = {...}`).
3. Adicione um card em `index.html`, na seção `#projetos`, com `data-tags` para o filtro
   (`powerbi` ou `claudecode` indica onde a análise foi criada) e o selo `origin pbi` / `origin cc`.
