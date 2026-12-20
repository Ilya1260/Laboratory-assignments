"""Виконувана приймальна модель для варіанта 2: Прокат камер."""
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Optional
import time


@dataclass(frozen=True)
class RentalRequest:
    id: str
    student_id: str
    start: int
    end: int
    cameras: int = 1


@dataclass
class CameraRental:
    capacity: int = 2
    day_minutes: int = 360
    max_extension: Optional[int] = None
    bookings: dict[str, RentalRequest] = field(default_factory=dict)
    audit_log: list[str] = field(default_factory=list)

    def max_occupied(self, extra: Optional[RentalRequest] = None, replace_id: Optional[str] = None) -> int:
        changes: dict[int, int] = defaultdict(int)
        for bid, req in self.bookings.items():
            if bid == replace_id:
                continue
            changes[req.start] += req.cameras
            changes[req.end] -= req.cameras
        if extra is not None:
            changes[extra.start] += extra.cameras
            changes[extra.end] -= extra.cameras
        occupied = 0
        peak = 0
        for minute in sorted(changes):
            occupied += changes[minute]
            if occupied > peak:
                peak = occupied
        return peak

    def decide(self, req: RentalRequest) -> str:
        """Повертає рішення без зміни стану журналу."""
        if self.capacity <= 0:
            raise ValueError("Місткість прокату має бути додатною.")
        if not isinstance(req.id, str) or not req.id.strip():
            return "invalid-id"
        if not isinstance(req.student_id, str) or not req.student_id.strip():
            return "missing-student-id"
        if (
            isinstance(req.start, bool)
            or isinstance(req.end, bool)
            or not isinstance(req.start, int)
            or not isinstance(req.end, int)
            or not (0 <= req.start < req.end <= self.day_minutes)
        ):
            return "invalid-time"
        if isinstance(req.cameras, bool) or not isinstance(req.cameras, int) or not (1 <= req.cameras <= self.capacity):
            return "invalid-cameras"
        if req.id in self.bookings:
            return "duplicate-retry" if self.bookings[req.id] == req else "id-conflict"
        if self.max_occupied(extra=req) > self.capacity:
            return "unavailable"
        return "accepted"

    def submit(self, req: RentalRequest) -> str:
        decision = self.decide(req)
        if decision == "accepted":
            self.bookings[req.id] = req
        self.audit_log.append(f"{req.id}:{req.student_id}:[{req.start},{req.end}):{req.cameras}->{decision}")
        return decision

    def extend(self, booking_id: str, extra_minutes: int, operator_approved: bool) -> str:
        if booking_id not in self.bookings:
            return "not-found"
        if not operator_approved:
            decision = "operator-approval-required"
        elif isinstance(extra_minutes, bool) or not isinstance(extra_minutes, int) or extra_minutes <= 0:
            decision = "invalid-extension"
        elif self.max_extension is not None and extra_minutes > self.max_extension:
            decision = "extension-limit-exceeded"
        else:
            old = self.bookings[booking_id]
            new_end = old.end + extra_minutes
            if new_end > self.day_minutes:
                decision = "invalid-time"
            else:
                updated = RentalRequest(old.id, old.student_id, old.start, new_end, old.cameras)
                if self.max_occupied(extra=updated, replace_id=booking_id) > self.capacity:
                    decision = "unavailable"
                else:
                    self.bookings[booking_id] = updated
                    decision = "extended"
        self.audit_log.append(f"EXTEND:{booking_id}:+{extra_minutes}:op={operator_approved}->{decision}")
        return decision


def scenarios():
    # Основний стан: 2 камери, [0, 360), одна камера вже зайнята на [40, 80)
    rental = CameraRental(capacity=2, day_minutes=360)
    assert rental.submit(RentalRequest("B0", "ST-001", 40, 80, 1)) == "accepted"

    # R1: валідація студентського ID, часу та кількості камер
    yield "T01", "R1", rental.submit(RentalRequest("B1", "", 0, 30, 1)), "missing-student-id"
    yield "T02", "R1", rental.submit(RentalRequest("B2", "ST-002", 300, 380, 1)), "invalid-time"
    yield "T03", "R1", rental.submit(RentalRequest("B3", "ST-003", 0, 30, 3)), "invalid-cameras"

    # R2: контроль правильності (1 камера [40,80), 2 камери [50,60) -> відмова, [80,100) -> допустимий)
    yield "T04", "R2", rental.max_occupied(), 1
    yield "T05", "R2", rental.submit(RentalRequest("B4", "ST-004", 50, 60, 2)), "unavailable"
    req_ok = RentalRequest("B5", "ST-005", 80, 100, 2)
    yield "T06", "R2", rental.submit(req_ok), "accepted"

    # R3: ідентичний ретрай і конфлікт ID без зміни журналу
    yield "T07", "R3", rental.submit(req_ok), "duplicate-retry"
    yield "T08", "R3", rental.submit(RentalRequest("B5", "ST-005", 80, 120, 2)), "id-conflict"
    yield "T09", "R3", len(rental.bookings), 2

    # R4: продовження без оператора та при зайнятому наступному інтервалі
    yield "T10", "R4", rental.extend("B0", 15, operator_approved=False), "operator-approval-required"
    yield "T11", "R4", rental.extend("B0", 15, operator_approved=True), "unavailable"

    # R5 (обов'язковий експеримент): обмеження продовження до 20 хвилин (до та після)
    exp_before = CameraRental(capacity=2, day_minutes=360, max_extension=None)
    assert exp_before.submit(RentalRequest("B0", "ST-001", 40, 80, 1)) == "accepted"
    yield "T12", "R5", exp_before.extend("B0", 30, operator_approved=True), "extended"

    exp_after = CameraRental(capacity=2, day_minutes=360, max_extension=20)
    assert exp_after.submit(RentalRequest("B0", "ST-001", 40, 80, 1)) == "accepted"
    yield "T13", "R5", exp_after.extend("B0", 30, operator_approved=True), "extension-limit-exceeded"
    yield "T14", "R5", exp_after.extend("B0", 20, operator_approved=True), "extended"

    # R6: аудит-лог
    yield "T15", "R6", len(rental.audit_log) >= 10 and "EXTEND:B0:+15:op=False->operator-approval-required" in rental.audit_log, True


def trace(requirements: set[str], tests: list[tuple[str, str, object, object]]) -> dict[str, list[str]]:
    edges: dict[str, set[str]] = defaultdict(set)
    for test_id, targets, *_ in tests:
        for key in targets.split(","):
            if key not in requirements:
                raise ValueError(f"{test_id}: невідома вимога {key}")
            edges[key].add(test_id)
    return {r: sorted(edges[r]) for r in sorted(requirements)}


if __name__ == "__main__":
    t0 = time.perf_counter()
    cases = list(scenarios())
    elapsed_ms = (time.perf_counter() - t0) * 1000
    for test_id, req, got, expected in cases:
        print(f"{test_id} | {req} | {got} | {expected}")
        assert got == expected, f"{test_id}: очікувалось {expected!r}, отримано {got!r}"
    coverage = trace({"R1", "R2", "R3", "R4", "R5", "R6"}, cases)
    assert all(coverage.values()), "Не всі вимоги покрито тестами"
    assert elapsed_ms < 10.0, f"Перевищено час виконання: {elapsed_ms:.2f} мс"
    print("Trace:", coverage)
    print(f"усі приймальні перевірки пройдено ({elapsed_ms:.3f} мс)")
