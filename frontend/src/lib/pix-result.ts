export type PixResult = { confirmed: boolean; title: string; message: string }

export function pixResult(data: unknown, consultationId: number): PixResult {
  if (!data || typeof data !== 'object' || !('id' in data) || data.id !== consultationId
    || !('status' in data) || typeof data.status !== 'string'
    || !('payment_status' in data) || typeof data.payment_status !== 'string'
    || !('needs_review' in data) || typeof data.needs_review !== 'boolean') {
    throw new Error('Resposta de verificação inválida. Confira Minhas consultas antes de repetir.')
  }
  const confirmed = data.status === 'confirmed' && data.payment_status === 'paid' && !data.needs_review
  return confirmed
    ? { confirmed, title: 'Consulta confirmada', message: 'Pagamento recebido e verificado. Confira os detalhes em Minhas consultas.' }
    : { confirmed, title: 'Verificação concluída — confira a situação', message: 'Pagamento em análise ou consulta não confirmada/encerrada. Não pague novamente; confira o histórico em Minhas consultas.' }
}
