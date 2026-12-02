export interface LinhaEmbed {
  macroprocesso: string
  unidade: string
  objetivo: string
  percentual: number
}

export interface ResumoEmbed {
  titulo: string
  geradoEm: Date
  filtros: string[]
  totais: { objetivos: number; metas: number; indicadores: number }
  mediaPercentual: number
  concluidas: number
  emAndamento: number
  linhas: LinhaEmbed[]
}

function esc(texto: string) {
  return texto
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
}

/**
 * Snapshot HTML autocontido (CSS inline, sem scripts nem dependências externas),
 * pronto para colar em qualquer página da faculdade.
 */
export function gerarHtmlEmbed(resumo: ResumoEmbed): string {
  const total = resumo.concluidas + resumo.emAndamento
  const graus = total > 0 ? Math.round((resumo.concluidas / total) * 360) : 0
  const pizza =
    total > 0
      ? `conic-gradient(#003399 0deg ${graus}deg, #0a0a0a ${graus}deg 360deg)`
      : 'conic-gradient(#d8dee8 0deg 360deg)'

  const cartao = (rotulo: string, valor: string) =>
    `<div style="flex:1 1 140px;border:1px solid #d8dee8;background:#fff;padding:12px 14px">` +
    `<div style="font-size:11px;font-weight:700;letter-spacing:.04em;text-transform:uppercase;color:#5c6570">${esc(rotulo)}</div>` +
    `<div style="margin-top:6px;font-size:28px;font-weight:700;color:#003399">${esc(valor)}</div></div>`

  const linhas = resumo.linhas
    .map((l) => {
      const largura = Math.max(0, Math.min(100, l.percentual))
      return (
        `<tr style="border-top:1px solid #d8dee8;vertical-align:top">` +
        `<td style="padding:8px 10px">${esc(l.macroprocesso)}</td>` +
        `<td style="padding:8px 10px">${esc(l.unidade)}</td>` +
        `<td style="padding:8px 10px">${esc(l.objetivo)}</td>` +
        `<td style="padding:8px 10px;min-width:120px">` +
        `<div style="font-weight:700;color:#003399">${l.percentual.toFixed(1)}%</div>` +
        `<div style="height:6px;background:#e8eef8;margin-top:4px"><div style="height:6px;width:${largura}%;background:#003399"></div></div>` +
        `</td></tr>`
      )
    })
    .join('')

  const filtros = resumo.filtros.length
    ? `<div style="margin-top:4px;font-size:12px;color:#5c6570">Filtros: ${resumo.filtros.map(esc).join(' · ')}</div>`
    : ''

  return (
    `<div style="font-family:'Source Sans 3',Arial,Helvetica,sans-serif;color:#0a0a0a;background:#f5f7fb;padding:16px;max-width:960px">` +
    `<h2 style="margin:0;font-size:22px;color:#002266">${esc(resumo.titulo)}</h2>` +
    `<div style="margin-top:4px;font-size:12px;color:#5c6570">Atualizado em ${esc(resumo.geradoEm.toLocaleString('pt-BR'))}</div>` +
    filtros +
    `<div style="display:flex;flex-wrap:wrap;gap:12px;margin-top:14px">` +
    cartao('Objetivos', String(resumo.totais.objetivos)) +
    cartao('Metas', String(resumo.totais.metas)) +
    cartao('Indicadores', String(resumo.totais.indicadores)) +
    cartao('Média de andamento', `${resumo.mediaPercentual.toFixed(1)}%`) +
    `</div>` +
    `<div style="display:flex;flex-wrap:wrap;align-items:center;gap:20px;margin-top:14px;border:1px solid #d8dee8;background:#fff;padding:14px">` +
    `<div style="width:110px;height:110px;border-radius:50%;background:${pizza};position:relative">` +
    `<div style="position:absolute;inset:26px;border-radius:50%;background:#fff"></div></div>` +
    `<div style="font-size:14px;line-height:1.8">` +
    `<div><span style="display:inline-block;width:10px;height:10px;background:#003399;margin-right:6px"></span>Concluídas: <strong>${resumo.concluidas}</strong></div>` +
    `<div><span style="display:inline-block;width:10px;height:10px;background:#0a0a0a;margin-right:6px"></span>Em andamento: <strong>${resumo.emAndamento}</strong></div>` +
    `</div></div>` +
    `<div style="margin-top:14px;overflow-x:auto;border:1px solid #d8dee8;background:#fff">` +
    `<table style="width:100%;border-collapse:collapse;font-size:13px;text-align:left">` +
    `<thead><tr style="background:#e8eef8;color:#002266">` +
    `<th style="padding:8px 10px">Macroprocesso</th><th style="padding:8px 10px">Unidade responsável</th>` +
    `<th style="padding:8px 10px">Objetivo</th><th style="padding:8px 10px">Percentual</th></tr></thead>` +
    `<tbody>${linhas || '<tr><td colspan="4" style="padding:14px;color:#5c6570">Nenhum dado para os filtros selecionados.</td></tr>'}</tbody>` +
    `</table></div></div>`
  )
}

export function baixarArquivo(nome: string, conteudo: Blob | string, mime: string) {
  const blob = typeof conteudo === 'string' ? new Blob([conteudo], { type: mime }) : conteudo
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = nome
  document.body.appendChild(a)
  a.click()
  a.remove()
  URL.revokeObjectURL(url)
}
