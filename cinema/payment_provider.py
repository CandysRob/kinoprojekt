"""
Testmakse: käitub nagu makseteenus, aga raha ei liigu.

Päris makseteenust pole veel valitud (SRS Q11). Kui see on valitud, tuleb asendada
see fail. Päris teenus suunab kasutaja oma lehele ja teatab tulemuse hiljem, seega
muutub siis ka pay_booking (booking_views.py): andmebaasi lukku ei tohi hoida
teenuse vastuse ootamise ajal.

Kaardi andmeid ei küsita ega salvestata, alles jääb ainult viide.
"""

from typing import NamedTuple
from uuid import uuid4


class ChargeResult(NamedTuple):
    status: str
    reference: str


def charge(amount, method, test_result):
    """Vastab alati tulemusega, mille kutsuja test_result-iga valis."""
    return ChargeResult(status=test_result, reference=f"TEST-{uuid4().hex[:12].upper()}")
