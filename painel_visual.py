from fastapi.responses import HTMLResponse


def gerar_html_painel() -> str:
    """
    Retorna a interface web autocontida (HTML5/CSS3/JS) para revisão visual
    lado a lado (Digitação vs. OCR vs. Base CPF) do APP-04 CrossCheck Registral.
    """
    return """<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>APP-04 | Painel de Revisão Registral (CrossCheck)</title>
  <style>
    :root {
      --bg: #f4f6f9;
      --surface: #ffffff;
      --border: #dce1e8;
      --text: #1e293b;
      --muted: #64748b;
      --primary: #1d4ed8;
      --ok-bg: #dcfce7;
      --ok-fg: #166534;
      --warn-bg: #fef3c7;
      --warn-fg: #92400e;
      --err-bg: #fee2e2;
      --err-fg: #991b1b;
    }
    * { box-sizing: border-box; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
    body { margin: 0; background: var(--bg); color: var(--text); }
    header {
      background: #0f172a; color: #f8fafc; padding: 16px 28px;
      display: flex; justify-content: space-between; align-items: center;
      border-bottom: 3px solid var(--primary);
    }
    header h1 { margin: 0; font-size: 1.15rem; letter-spacing: 0.3px; }
    header span { font-size: 0.85rem; color: #94a3b8; }
    .container { max-width: 1200px; margin: 24px auto; padding: 0 20px; }
    .toolbar {
      background: var(--surface); border: 1px solid var(--border); border-radius: 10px;
      padding: 16px 20px; display: flex; flex-wrap: wrap; gap: 12px; align-items: center;
      margin-bottom: 20px; box-shadow: 0 1px 3px rgba(0,0,0,0.04);
    }
    .toolbar label { font-weight: 600; font-size: 0.9rem; }
    select, input, button {
      padding: 8px 12px; border-radius: 6px; border: 1px solid var(--border); font-size: 0.9rem;
    }
    button {
      background: var(--primary); color: #fff; border: none; font-weight: 600; cursor: pointer;
      transition: opacity 0.15s;
    }
    button:hover { opacity: 0.9; }
    button.btn-ok { background: #15803d; }
    button.btn-err { background: #b91c1c; }
    .status-banner {
      border-radius: 10px; padding: 18px 22px; margin-bottom: 20px;
      display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px;
      border: 1px solid var(--border);
    }
    .status-COMPATIBLE { background: var(--ok-bg); color: var(--ok-fg); border-color: #86efac; }
    .status-INCONCLUSIVE { background: var(--warn-bg); color: var(--warn-fg); border-color: #fcd34d; }
    .status-DIVERGENT { background: var(--err-bg); color: var(--err-fg); border-color: #fca5a5; }
    .badge {
      padding: 6px 14px; border-radius: 999px; font-weight: 700; font-size: 0.85rem;
      background: rgba(255,255,255,0.75);
    }
    .card {
      background: var(--surface); border: 1px solid var(--border); border-radius: 10px;
      padding: 20px; margin-bottom: 20px; box-shadow: 0 1px 3px rgba(0,0,0,0.04);
    }
    .card h2 { margin: 0 0 14px 0; font-size: 1rem; color: #0f172a; }
    table { width: 100%; border-collapse: collapse; font-size: 0.92rem; }
    th, td { padding: 12px 10px; border-bottom: 1px solid var(--border); text-align: left; vertical-align: top; }
    th { background: #f8fafc; color: var(--muted); font-weight: 600; font-size: 0.8rem; text-transform: uppercase; }
    .pill {
      display: inline-block; padding: 3px 9px; border-radius: 6px; font-size: 0.78rem; font-weight: 600;
    }
    .pill-ok { background: var(--ok-bg); color: var(--ok-fg); }
    .pill-warn { background: var(--warn-bg); color: var(--warn-fg); }
    .pill-err { background: var(--err-bg); color: var(--err-fg); }
    .diff-highlight { background: #fef08a; padding: 2px 4px; border-radius: 4px; font-weight: 600; }
    .subtext { display: block; font-size: 0.78rem; color: var(--muted); margin-top: 3px; }
    .alerts-box ul { margin: 8px 0 0 0; padding-left: 20px; }
    .alerts-box li { margin-bottom: 6px; font-weight: 500; }
    .human-actions {
      display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px;
      background: #f8fafc; padding: 14px 18px; border-radius: 8px; border: 1px dashed #cbd5e1;
    }
    .timer-tag { font-family: monospace; font-size: 0.9rem; color: #334155; }
  </style>
</head>
<body>
  <header>
    <div>
      <h1>APP-04 · CrossCheck Registral &amp; Validadores Especializados</h1>
      <span>Painel de Triagem Assistida (Human-in-the-Loop) — Pré-lavratura de Assento de Óbito</span>
    </div>
    <span id="clockTag">API FastAPI Local</span>
  </header>

  <div class="container">
    <div class="toolbar">
      <label for="cenarioSelect">Cenário de Demonstração:</label>
      <select id="cenarioSelect" onchange="carregarCenario()">
        <option value="INCONCLUSIVE_OCR">1. INCONCLUSIVE — Borrão no Scanner (OCR Confiança 62%)</option>
        <option value="INCONCLUSIVE_FONETICO">2. INCONCLUSIVE — Variação Fonética (Thiago Sousa vs. Tiago Souza)</option>
        <option value="COMPATIBLE_OK">3. COMPATIBLE — Assento Íntegro (Despacho Automático)</option>
        <option value="DIVERGENT_CRONO">4. DIVERGENT — Erro Cronológico (DeathGuard: Óbito &lt; Nascimento)</option>
        <option value="DIVERGENT_FILIACAO">5. DIVERGENT — Inversão de Filiação (ParentGuard: Declarante == Pai)</option>
      </select>

      <label for="apiKeyInput">X-API-Key:</label>
      <input type="text" id="apiKeyInput" value="poc-ine5448-secret-key" style="width: 210px;" />

      <button onclick="executarValidacao()">Reavaliar na API (/api/v1/validar/assento)</button>
    </div>

    <div id="statusBanner" class="status-banner status-INCONCLUSIVE">
      <div>
        <strong id="bannerTitulo">Parecer Consolidado: AGUARDANDO ANÁLISE</strong>
        <div id="bannerSubtitulo" style="font-size: 0.88rem; margin-top: 4px;">Selecione um cenário ou clique em Reavaliar.</div>
      </div>
      <span id="bannerBadge" class="badge">INCONCLUSIVE</span>
    </div>

    <div class="card">
      <h2>Comparação Multifonte Lado a Lado (Digitação × OCR Declaração × Base CPF)</h2>
      <table>
        <thead>
          <tr>
            <th style="width: 17%;">Atributo</th>
            <th style="width: 23%;">Digitado (Escrevente)</th>
            <th style="width: 23%;">OCR (Declaração Óbito)</th>
            <th style="width: 20%;">Base Externa (CPF)</th>
            <th style="width: 17%;">Status &amp; Score</th>
          </tr>
        </thead>
        <tbody id="tabelaComparacao"></tbody>
      </table>
    </div>

    <div class="card alerts-box" id="cardAlertas" style="display: none;">
      <h2>Diagnóstico Explicável dos Validadores (DeathGuard / ParentGuard / OCR)</h2>
      <ul id="listaAlertas"></ul>
    </div>

    <div class="card" id="cardDecisaoHumana">
      <h2>Resolução Rápida pelo Escrevente (Mitigação do Custo de Abstenção)</h2>
      <div class="human-actions">
        <div>
          <div style="font-weight: 600; font-size: 0.92rem;">Ação do Operador na Fila INCONCLUSIVE:</div>
          <span class="timer-tag" id="timerRevisao">Tempo decorrido nesta revisão: 0.0s</span>
        </div>
        <div style="display: flex; gap: 10px;">
          <button class="btn-ok" onclick="registrarDecisaoHumana('APROVADO_APOS_CONFERENCIA')">
            ✓ Confirmar Documento &amp; Lavrar Assento
          </button>
          <button class="btn-err" onclick="registrarDecisaoHumana('BLOQUEADO_DIVERGENCIA_REAL')">
            ✕ Rejeitar &amp; Devolver ao Balcão
          </button>
        </div>
      </div>
      <div id="feedbackHumano" style="margin-top: 12px; font-weight: 600; font-size: 0.9rem;"></div>
    </div>
  </div>

  <script>
    const CENARIOS = {
      INCONCLUSIVE_OCR: {
        id_transacao: "DEMO-WS-001",
        atributos: [
          {
            campo: "nome_falecido",
            evidencias: [
              { origem: "DIGITADO_USUARIO", valor_bruto: "Carlos Eduardo Mendes", valor_normalizado: "CARLOS EDUARDO MENDES", confianca_fonte: 0.95 },
              { origem: "OCR_DECLARACAO_OBITO", valor_bruto: "C4RL0S EDUARD0 M3NDES", valor_normalizado: "C4RL0S EDUARD0 M3NDES", confianca_fonte: 0.62 },
              { origem: "BASE_ESTRUTURADA_CPF", valor_bruto: "CARLOS EDUARDO MENDES", valor_normalizado: "CARLOS EDUARDO MENDES", confianca_fonte: 0.99 }
            ],
            status_consolidado: "INCONCLUSIVE",
            score_similaridade: 1.0,
            explicacao: "Qualidade do OCR abaixo de 75% (62%). Abstenção calibrada ativada."
          },
          {
            campo: "data_nascimento",
            evidencias: [
              { origem: "DIGITADO_USUARIO", valor_bruto: "1958-04-12T00:00:00", valor_normalizado: "1958-04-12", confianca_fonte: 0.95 },
              { origem: "OCR_DECLARACAO_OBITO", valor_bruto: "1958-04-12T00:00:00", valor_normalizado: "1958-04-12", confianca_fonte: 0.91 },
              { origem: "BASE_ESTRUTURADA_CPF", valor_bruto: "1958-04-12T00:00:00", valor_normalizado: "1958-04-12", confianca_fonte: 0.99 }
            ],
            status_consolidado: "COMPATIBLE",
            score_similaridade: 1.0,
            explicacao: "Datas convergentes."
          },
          {
            campo: "data_obito",
            evidencias: [
              { origem: "DIGITADO_USUARIO", valor_bruto: "2026-11-20T00:00:00", valor_normalizado: "2026-11-20", confianca_fonte: 0.95 },
              { origem: "OCR_DECLARACAO_OBITO", valor_bruto: "2026-11-20T00:00:00", valor_normalizado: "2026-11-20", confianca_fonte: 0.92 }
            ],
            status_consolidado: "COMPATIBLE",
            score_similaridade: 1.0,
            explicacao: "Data de óbito posterior ao nascimento."
          },
          {
            campo: "nome_declarante",
            evidencias: [{ origem: "DIGITADO_USUARIO", valor_bruto: "Mariana Costa Mendes", valor_normalizado: "MARIANA COSTA MENDES", confianca_fonte: 0.95 }],
            status_consolidado: "COMPATIBLE", score_similaridade: 1.0, explicacao: "Declarante válido."
          },
          {
            campo: "nome_pai",
            evidencias: [{ origem: "DIGITADO_USUARIO", valor_bruto: "Jose Roberto Mendes", valor_normalizado: "JOSE ROBERTO MENDES", confianca_fonte: 0.95 }],
            status_consolidado: "COMPATIBLE", score_similaridade: 1.0, explicacao: "Filiação paterna válida."
          },
          {
            campo: "nome_mae",
            evidencias: [{ origem: "DIGITADO_USUARIO", valor_bruto: "Helena Souza Mendes", valor_normalizado: "HELENA SOUZA MENDES", confianca_fonte: 0.95 }],
            status_consolidado: "COMPATIBLE", score_similaridade: 1.0, explicacao: "Filiação materna válida."
          }
        ]
      },
      INCONCLUSIVE_FONETICO: {
        id_transacao: "DEMO-WS-002",
        atributos: [
          {
            campo: "nome_falecido",
            evidencias: [
              { origem: "DIGITADO_USUARIO", valor_bruto: "Thiago Sousa", valor_normalizado: "THIAGO SOUSA", confianca_fonte: 0.95 },
              { origem: "OCR_DECLARACAO_OBITO", valor_bruto: "Tiago Souza", valor_normalizado: "TIAGO SOUZA", confianca_fonte: 0.93 },
              { origem: "BASE_ESTRUTURADA_CPF", valor_bruto: "THIAGO SOUSA", valor_normalizado: "THIAGO SOUSA", confianca_fonte: 0.99 }
            ],
            status_consolidado: "INCONCLUSIVE",
            score_similaridade: 0.88,
            explicacao: "Zona de dúvida moderada (60% a 90%) por variação ortográfica H/Z."
          },
          { campo: "data_nascimento", evidencias: [{ origem: "DIGITADO_USUARIO", valor_bruto: "1982-09-10T00:00:00", valor_normalizado: "1982-09-10", confianca_fonte: 0.95 }], status_consolidado: "COMPATIBLE", score_similaridade: 1.0, explicacao: "OK" },
          { campo: "data_obito", evidencias: [{ origem: "DIGITADO_USUARIO", valor_bruto: "2026-11-18T00:00:00", valor_normalizado: "2026-11-18", confianca_fonte: 0.95 }], status_consolidado: "COMPATIBLE", score_similaridade: 1.0, explicacao: "OK" },
          { campo: "nome_declarante", evidencias: [{ origem: "DIGITADO_USUARIO", valor_bruto: "Bruna Almeida", valor_normalizado: "BRUNA ALMEIDA", confianca_fonte: 0.95 }], status_consolidado: "COMPATIBLE", score_similaridade: 1.0, explicacao: "OK" },
          { campo: "nome_pai", evidencias: [{ origem: "DIGITADO_USUARIO", valor_bruto: "Marcos Sousa", valor_normalizado: "MARCOS SOUSA", confianca_fonte: 0.95 }], status_consolidado: "COMPATIBLE", score_similaridade: 1.0, explicacao: "OK" },
          { campo: "nome_mae", evidencias: [{ origem: "DIGITADO_USUARIO", valor_bruto: "Sandra Lima", valor_normalizado: "SANDRA LIMA", confianca_fonte: 0.95 }], status_consolidado: "COMPATIBLE", score_similaridade: 1.0, explicacao: "OK" }
        ]
      },
      COMPATIBLE_OK: {
        id_transacao: "DEMO-WS-003",
        atributos: [
          {
            campo: "nome_falecido",
            evidencias: [
              { origem: "DIGITADO_USUARIO", valor_bruto: "Beatriz Helena Nogueira", valor_normalizado: "BEATRIZ HELENA NOGUEIRA", confianca_fonte: 0.95 },
              { origem: "OCR_DECLARACAO_OBITO", valor_bruto: "BEATRIZ HELENA NOGUEIRA", valor_normalizado: "BEATRIZ HELENA NOGUEIRA", confianca_fonte: 0.96 },
              { origem: "BASE_ESTRUTURADA_CPF", valor_bruto: "BEATRIZ HELENA NOGUEIRA", valor_normalizado: "BEATRIZ HELENA NOGUEIRA", confianca_fonte: 0.99 }
            ],
            status_consolidado: "COMPATIBLE", score_similaridade: 1.0, explicacao: "100% convergente."
          },
          { campo: "data_nascimento", evidencias: [{ origem: "DIGITADO_USUARIO", valor_bruto: "1949-02-14T00:00:00", valor_normalizado: "1949-02-14", confianca_fonte: 0.95 }], status_consolidado: "COMPATIBLE", score_similaridade: 1.0, explicacao: "OK" },
          { campo: "data_obito", evidencias: [{ origem: "DIGITADO_USUARIO", valor_bruto: "2026-11-19T00:00:00", valor_normalizado: "2026-11-19", confianca_fonte: 0.95 }], status_consolidado: "COMPATIBLE", score_similaridade: 1.0, explicacao: "OK" },
          { campo: "nome_declarante", evidencias: [{ origem: "DIGITADO_USUARIO", valor_bruto: "Rafael Nogueira", valor_normalizado: "RAFAEL NOGUEIRA", confianca_fonte: 0.95 }], status_consolidado: "COMPATIBLE", score_similaridade: 1.0, explicacao: "OK" },
          { campo: "nome_pai", evidencias: [{ origem: "DIGITADO_USUARIO", valor_bruto: "Geraldo Nogueira", valor_normalizado: "GERALDO NOGUEIRA", confianca_fonte: 0.95 }], status_consolidado: "COMPATIBLE", score_similaridade: 1.0, explicacao: "OK" },
          { campo: "nome_mae", evidencias: [{ origem: "DIGITADO_USUARIO", valor_bruto: "Lucia Nogueira", valor_normalizado: "LUCIA NOGUEIRA", confianca_fonte: 0.95 }], status_consolidado: "COMPATIBLE", score_similaridade: 1.0, explicacao: "OK" }
        ]
      },
      DIVERGENT_CRONO: {
        id_transacao: "DEMO-WS-004",
        atributos: [
          {
            campo: "nome_falecido",
            evidencias: [
              { origem: "DIGITADO_USUARIO", valor_bruto: "Antonio Carlos Mendes", valor_normalizado: "ANTONIO CARLOS MENDES", confianca_fonte: 0.95 },
              { origem: "OCR_DECLARACAO_OBITO", valor_bruto: "ANTONIO CARLOS MENDES", valor_normalizado: "ANTONIO CARLOS MENDES", confianca_fonte: 0.94 }
            ],
            status_consolidado: "COMPATIBLE", score_similaridade: 1.0, explicacao: "OK"
          },
          { campo: "data_nascimento", evidencias: [{ origem: "DIGITADO_USUARIO", valor_bruto: "1990-08-25T00:00:00", valor_normalizado: "1990-08-25", confianca_fonte: 0.95 }], status_consolidado: "COMPATIBLE", score_similaridade: 1.0, explicacao: "OK" },
          { campo: "data_obito", evidencias: [{ origem: "DIGITADO_USUARIO", valor_bruto: "1989-05-10T00:00:00", valor_normalizado: "1989-05-10", confianca_fonte: 0.95 }], status_consolidado: "COMPATIBLE", score_similaridade: 1.0, explicacao: "Data digitada invertida." },
          { campo: "nome_declarante", evidencias: [{ origem: "DIGITADO_USUARIO", valor_bruto: "Lucas Mendes", valor_normalizado: "LUCAS MENDES", confianca_fonte: 0.95 }], status_consolidado: "COMPATIBLE", score_similaridade: 1.0, explicacao: "OK" },
          { campo: "nome_pai", evidencias: [{ origem: "DIGITADO_USUARIO", valor_bruto: "Joao Mendes", valor_normalizado: "JOAO MENDES", confianca_fonte: 0.95 }], status_consolidado: "COMPATIBLE", score_similaridade: 1.0, explicacao: "OK" },
          { campo: "nome_mae", evidencias: [{ origem: "DIGITADO_USUARIO", valor_bruto: "Ana Mendes", valor_normalizado: "ANA MENDES", confianca_fonte: 0.95 }], status_consolidado: "COMPATIBLE", score_similaridade: 1.0, explicacao: "OK" }
        ]
      },
      DIVERGENT_FILIACAO: {
        id_transacao: "DEMO-WS-005",
        atributos: [
          {
            campo: "nome_falecido",
            evidencias: [
              { origem: "DIGITADO_USUARIO", valor_bruto: "Daniela Cristina Barbosa", valor_normalizado: "DANIELA CRISTINA BARBOSA", confianca_fonte: 0.95 },
              { origem: "OCR_DECLARACAO_OBITO", valor_bruto: "DANIELA CRISTINA BARBOSA", valor_normalizado: "DANIELA CRISTINA BARBOSA", confianca_fonte: 0.95 }
            ],
            status_consolidado: "COMPATIBLE", score_similaridade: 1.0, explicacao: "OK"
          },
          { campo: "data_nascimento", evidencias: [{ origem: "DIGITADO_USUARIO", valor_bruto: "1965-03-11T00:00:00", valor_normalizado: "1965-03-11", confianca_fonte: 0.95 }], status_consolidado: "COMPATIBLE", score_similaridade: 1.0, explicacao: "OK" },
          { campo: "data_obito", evidencias: [{ origem: "DIGITADO_USUARIO", valor_bruto: "2026-11-21T00:00:00", valor_normalizado: "2026-11-21", confianca_fonte: 0.95 }], status_consolidado: "COMPATIBLE", score_similaridade: 1.0, explicacao: "OK" },
          { campo: "nome_declarante", evidencias: [{ origem: "DIGITADO_USUARIO", valor_bruto: "Sebastiao Almeida Rocha", valor_normalizado: "SEBASTIAO ALMEIDA ROCHA", confianca_fonte: 0.95 }], status_consolidado: "COMPATIBLE", score_similaridade: 1.0, explicacao: "Digitado por engano no campo errado." },
          { campo: "nome_pai", evidencias: [{ origem: "DIGITADO_USUARIO", valor_bruto: "Sebastiao Almeida Rocha", valor_normalizado: "SEBASTIAO ALMEIDA ROCHA", confianca_fonte: 0.95 }], status_consolidado: "COMPATIBLE", score_similaridade: 1.0, explicacao: "Mesmo nome do declarante." },
          { campo: "nome_mae", evidencias: [{ origem: "DIGITADO_USUARIO", valor_bruto: "Terezinha Barbosa", valor_normalizado: "TEREZINHA BARBOSA", confianca_fonte: 0.95 }], status_consolidado: "COMPATIBLE", score_similaridade: 1.0, explicacao: "OK" }
        ]
      }
    };

    const ROTULOS_CAMPOS = {
      nome_falecido: "Nome do Falecido",
      data_nascimento: "Data de Nascimento",
      data_obito: "Data do Óbito",
      nome_declarante: "Nome do Declarante",
      nome_pai: "Filiação (Pai)",
      nome_mae: "Filiação (Mãe)"
    };

    let inicioRevisao = Date.now();
    setInterval(() => {
      const seg = ((Date.now() - inicioRevisao) / 1000).toFixed(1);
      document.getElementById("timerRevisao").textContent = `Tempo decorrido nesta revisão: ${seg}s`;
    }, 200);

    function extrairFonte(evidencias, origem) {
      const ev = evidencias.find(e => e.origem === origem);
      if (!ev) return "<span class='subtext'>— Não informado —</span>";
      const valorLimpo = ev.valor_bruto.replace("T00:00:00", "");
      const confPct = Math.round(ev.confianca_fonte * 100);
      const destaque = (origem === "OCR_DECLARACAO_OBITO" && ev.confianca_fonte < 0.75)
        ? `<span class="diff-highlight">${valorLimpo}</span>`
        : `<strong>${valorLimpo}</strong>`;
      return `${destaque}<span class="subtext">Confiança: ${confPct}%</span>`;
    }

    function renderizarTabela(payload, respostaApi) {
      const tbody = document.getElementById("tabelaComparacao");
      tbody.innerHTML = "";

      payload.atributos.forEach(attr => {
        let statusFinal = attr.status_consolidado;
        if (respostaApi.parecer_global === "DIVERGENT" && (attr.campo === "data_obito" || attr.campo === "nome_declarante")) {
          if (respostaApi.alertas_criticos.some(a => a.toLowerCase().includes("óbito") && attr.campo === "data_obito")) {
            statusFinal = "DIVERGENT";
          }
          if (respostaApi.alertas_criticos.some(a => a.toLowerCase().includes("filiação") && attr.campo === "nome_declarante")) {
            statusFinal = "DIVERGENT";
          }
        }

        const pillClass = statusFinal === "COMPATIBLE" ? "pill-ok" : (statusFinal === "INCONCLUSIVE" ? "pill-warn" : "pill-err");
        const tr = document.createElement("tr");
        tr.innerHTML = `
          <td><strong>${ROTULOS_CAMPOS[attr.campo] || attr.campo}</strong></td>
          <td>${extrairFonte(attr.evidencias, "DIGITADO_USUARIO")}</td>
          <td>${extrairFonte(attr.evidencias, "OCR_DECLARACAO_OBITO")}</td>
          <td>${extrairFonte(attr.evidencias, "BASE_ESTRUTURADA_CPF")}</td>
          <td>
            <span class="pill ${pillClass}">${statusFinal}</span>
            <span class="subtext">${attr.explicacao}</span>
          </td>
        `;
        tbody.appendChild(tr);
      });
    }

    async function executarValidacao() {
      const chave = document.getElementById("cenarioSelect").value;
      const apiKey = document.getElementById("apiKeyInput").value;
      const payload = CENARIOS[chave];
      inicioRevisao = Date.now();
      document.getElementById("feedbackHumano").textContent = "";

      try {
        const resp = await fetch("/api/v1/validar/assento", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-API-Key": apiKey
          },
          body: JSON.stringify(payload)
        });

        if (!resp.ok) {
          const err = await resp.json();
          alert("Erro na API (" + resp.status + "): " + JSON.stringify(err.detail || err));
          return;
        }

        const data = await resp.json();
        const banner = document.getElementById("statusBanner");
        banner.className = "status-banner status-" + data.parecer_global;
        document.getElementById("bannerBadge").textContent = data.parecer_global;
        document.getElementById("bannerTitulo").textContent = `Transação ${data.id_transacao || payload.id_transacao} — Parecer: ${data.parecer_global}`;
        const subMsgs = {
          COMPATIBLE: "Todas as fontes convergem e não há violações cronológicas ou de filiação. Despacho automático liberado.",
          INCONCLUSIVE: "Abstenção calibrada ativada por ruído/ambiguidade. Conferência humana assistida recomendada.",
          DIVERGENT: `Bloqueio preventivo acionado (${data.total_alertas_criticos} alerta(s) crítico(s) detectado(s)).`
        };
        document.getElementById("bannerSubtitulo").textContent = subMsgs[data.parecer_global] || "Análise multifonte concluída.";

        const cardAlertas = document.getElementById("cardAlertas");
        const listaAlertas = document.getElementById("listaAlertas");
        listaAlertas.innerHTML = "";

        if (data.alertas_criticos && data.alertas_criticos.length > 0) {
          cardAlertas.style.display = "block";
          data.alertas_criticos.forEach(alerta => {
            const li = document.createElement("li");
            li.textContent = alerta;
            listaAlertas.appendChild(li);
          });
        } else {
          cardAlertas.style.display = "none";
        }

        renderizarTabela(payload, data);
      } catch (e) {
        alert("Não foi possível conectar ao endpoint /api/v1/validar/assento: " + e.message);
      }
    }

    function carregarCenario() {
      executarValidacao();
    }

    function registrarDecisaoHumana(decisao) {
      const seg = ((Date.now() - inicioRevisao) / 1000).toFixed(1);
      const feedback = document.getElementById("feedbackHumano");
      if (decisao === "APROVADO_APOS_CONFERENCIA") {
        feedback.style.color = "#166534";
        feedback.textContent = `✓ Assento liberado para lavratura pelo escrevente em ${seg}s (auditoria registrada).`;
      } else {
        feedback.style.color = "#991b1b";
        feedback.textContent = `✕ Assento bloqueado pelo escrevente em ${seg}s — devolvido para retificação documental.`;
      }
    }

    window.onload = executarValidacao;
  </script>
</body>
</html>"""