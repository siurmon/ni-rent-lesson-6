import pytest
from src.manager import Manager
from src.models import Parameters, Bill, Transfer, Tenant


def test_settlement_cost_integrity():
    manager = Manager(Parameters())

    apartment_key = "apart-polanka"
    year = 2025
    month = 1

    # Pobranie całkowitych kosztów mieszkania
    total_cost = manager.get_apartment_costs(
        apartment_key, year, month
    )

    # Utworzenie rozliczenia mieszkania
    settlement = manager.get_settlement(
        apartment_key, year, month
    )

    assert settlement is not None

    # Utworzenie rozliczeń wszystkich lokatorów
    tenant_settlements = manager.create_tenants_settlements(
        settlement
    )

    assert tenant_settlements

    # Obliczenie sumy obciążeń lokatorów
    total_due = sum(
        tenant.total_due_pln
        for tenant in tenant_settlements
    )

    # Sprawdzenie integralności finansowej
    assert total_due == pytest.approx(
        total_cost, abs=1e-8, rel=0
    ), "Suma obciążeń lokatorów nie zgadza się z kosztami mieszkania"

def test_get_debtors(monkeypatch):

    monkeypatch.setattr(Manager, "load_data", lambda self: None)

    manager = Manager(Parameters())

    manager.tenants = {
        f"tenant-{i}": Tenant(
            name=f"Tenant {i}",
            apartment="apart-polanka",
            room=f"room-{i}",
            rent_pln=1500,
            deposit_pln=3000,
            date_agreement_from="2025-01-01",
            date_agreement_to="2025-12-31"
        )
        for i in range(1, 5)
    }

    manager.transfers = [
        Transfer(
            amount_pln=amount,
            date="2025-01-05",
            settlement_year=2025,
            settlement_month=1,
            tenant=tenant_key
        )
        for tenant_key, amount in [
            ("tenant-1", 500),
            ("tenant-1", 500),
            ("tenant-2", 1500),
            ("tenant-3", 2000)
        ]
    ]

    debtors = manager.get_debtors("apart-polanka", 1, 2025)

    assert debtors == [
        manager.tenants["tenant-1"],
        manager.tenants["tenant-4"]
    ]

@pytest.fixture
def tax_manager(monkeypatch):
    monkeypatch.setattr(Manager, "load_data", lambda self: None)

    manager = Manager(Parameters())

    manager.transfers = [
        Transfer(
            amount_pln=1000,
            date="2025-01-05",
            settlement_year=2025,
            settlement_month=1,
            tenant="tenant-1"
        ),
        Transfer(
            amount_pln=500,
            date="2025-01-10",
            settlement_year=2025,
            settlement_month=1,
            tenant="tenant-2"
        ),
        Transfer(
            amount_pln=100,
            date="2025-02-05",
            settlement_year=2025,
            settlement_month=2,
            tenant="tenant-1"
        ),
        Transfer(
            amount_pln=2000,
            date="2024-01-05",
            settlement_year=2024,
            settlement_month=1,
            tenant="tenant-1"
        )
    ]

    return manager


def test_get_tax(tax_manager):
    assert tax_manager.get_tax(2025, 1, 0.085) == 128


def test_get_tax_different_month(tax_manager):
    assert tax_manager.get_tax(2025, 2, 0.085) == 9


def test_get_tax_no_transfers(tax_manager):
    assert tax_manager.get_tax(2025, 3, 0.085) == 0


def test_get_tax_different_rate(tax_manager):
    assert tax_manager.get_tax(2025, 1, 0.125) == 188


def test_get_tax_invalid_month(tax_manager):
    with pytest.raises(ValueError):
        tax_manager.get_tax(2025, 13, 0.085)