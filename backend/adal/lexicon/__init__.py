"""Словари признаков RU / KK / смешанные.

Все шаблоны — регулярные выражения, применяются к тексту в нижнем регистре.
Составлены по ТЗ (разделы 4.1, 9, 12) и обучающей части данных; валидационная часть
для подбора словарей не использовалась.
"""

from .schemes import (  # noqa: F401
    BANK_PROVIDED,
    BOOKING_FREE,
    BOOKING_KW,
    DEVELOPER_NAMED,
    DIRECT_KW,
    DIRECT_SIGNAL,
    NEGATION,
    PAY_SIGNAL,
    PRELIMINARY,
    REPORTED,
    SHARE,
    WARNING,
)
from .prices import BOOKING_CTX, DEPOSIT_CTX, FULL_CTX, MONTHLY_CTX  # noqa: F401
