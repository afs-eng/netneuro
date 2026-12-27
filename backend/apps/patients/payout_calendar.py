"""Calendário financeiro puro; não fecha contas nem executa transferências."""

from dataclasses import dataclass
from datetime import date, datetime
from zoneinfo import ZoneInfo

BRASILIA = ZoneInfo('America/Sao_Paulo')
FIRST_CYCLE_START = datetime(2027, 1, 1, tzinfo=BRASILIA)


def _in_brasilia(value: datetime) -> datetime:
    if not isinstance(value, datetime):
        raise TypeError('Informe um instante com data, horário e fuso.')
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError('O instante precisa ter fuso horário explícito.')
    return value.astimezone(BRASILIA)


def _next_month(year: int, month: int) -> tuple[int, int]:
    return (year + 1, 1) if month == 12 else (year, month + 1)


@dataclass(frozen=True)
class PayoutCycle:
    starts_at: datetime
    start_inclusive: bool
    ends_at: datetime  # Limite final inclusivo: término exatamente às 17h pertence aqui.
    invoice_deadline_at: datetime  # Limite exclusivo, às 00h do dia 21.
    expected_payment_date: date  # Previsão contratual, nunca ordem de transferência.

    def is_before_invoice_deadline(self, received_at: datetime) -> bool:
        """Compara só o prazo; não aprova nota, competência fiscal ou elegibilidade."""
        return _in_brasilia(received_at) < self.invoice_deadline_at


def cycle_for_completion(completed_at: datetime) -> PayoutCycle:
    """Calcula pelo término informado, nunca por agenda ou instante de registro.

    A declaração e os registros tardios são tratados pela integração de remuneração.
    Instantes anteriores ao primeiro ciclo não recebem backfill neste cálculo.
    """
    local = _in_brasilia(completed_at)
    if local < FIRST_CYCLE_START:
        raise ValueError('O calendário financeiro começa em 01/01/2027, em Brasília.')

    year, month = local.year, local.month
    ends_at = datetime(year, month, 20, 17, tzinfo=BRASILIA)
    if local > ends_at:
        year, month = _next_month(year, month)
        ends_at = datetime(year, month, 20, 17, tzinfo=BRASILIA)

    first_cycle = (year, month) == (2027, 1)
    if first_cycle:
        starts_at = FIRST_CYCLE_START
    else:
        previous_year, previous_month = (year - 1, 12) if month == 1 else (year, month - 1)
        starts_at = datetime(previous_year, previous_month, 20, 17, tzinfo=BRASILIA)

    payment_year, payment_month = _next_month(year, month)
    return PayoutCycle(
        starts_at=starts_at,
        start_inclusive=first_cycle,
        ends_at=ends_at,
        invoice_deadline_at=datetime(year, month, 21, tzinfo=BRASILIA),
        expected_payment_date=date(payment_year, payment_month, 5),
    )
