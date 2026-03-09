"""
Тесты проверки совместимости.
"""

import pytest
from common.services.compatibility import CompatibilityChecker, CompatibilityIssue
from common.models import Build, BuildItem


class TestCompatibilityChecker:
    """Тесты проверки совместимости."""

    def test_check_missing_components(self, db_session):
        """Проверка отсутствия обязательных компонентов."""
        checker = CompatibilityChecker(db_session)

        build = Build(name="Test", build_type="custom")
        build.items = []

        issues = checker.check_build(build)

        # Должны быть ошибки об отсутствующих компонентах
        missing_issues = [i for i in issues if i.category == "missing"]
        assert len(missing_issues) > 0

    def test_check_socket_compatibility(self, db_session, components_dict):
        """Проверка совместимости сокета CPU и материнской платы."""
        checker = CompatibilityChecker(db_session)

        # Intel CPU + AMD материнская плата
        intel_cpu = next(c for c in components_dict["CPU"] if "Intel" in c.name)
        amd_mb = next(c for c in components_dict["Motherboard"] if "AM4" in str(c.specs.get("socket", "")))

        build = Build(name="Test", build_type="custom")
        build.items = [
            BuildItem(component=intel_cpu, component_id=intel_cpu.id, quantity=1),
            BuildItem(component=amd_mb, component_id=amd_mb.id, quantity=1),
        ]

        issues = checker.check_build(build)

        # Должна быть ошибка совместимости сокета
        socket_issues = [i for i in issues if i.category == "socket"]
        assert len(socket_issues) > 0
        assert socket_issues[0].level == "error"

    def test_check_compatible_socket(self, db_session, components_dict):
        """Проверка совместимого сокета."""
        checker = CompatibilityChecker(db_session)

        # Intel CPU + Intel материнская плата
        intel_cpu = next(c for c in components_dict["CPU"] if "Intel" in c.name and c.stock > 0)
        intel_mb = next(c for c in components_dict["Motherboard"] if "LGA1700" in str(c.specs.get("socket", "")))

        build = Build(name="Test", build_type="custom")
        build.items = [
            BuildItem(component=intel_cpu, component_id=intel_cpu.id, quantity=1),
            BuildItem(component=intel_mb, component_id=intel_mb.id, quantity=1),
        ]

        issues = checker.check_build(build)

        # Не должно быть ошибок сокета
        socket_issues = [i for i in issues if i.category == "socket"]
        assert len(socket_issues) == 0

    def test_check_ram_type_compatibility(self, db_session, components_dict):
        """Проверка совместимости типа RAM."""
        checker = CompatibilityChecker(db_session)

        # DDR4 материнская плата + DDR5 память
        mb_ddr4 = next(c for c in components_dict["Motherboard"] if c.specs.get("ram_type") == "DDR4")
        ram_ddr5 = next(c for c in components_dict["RAM"] if c.specs.get("type") == "DDR5")

        build = Build(name="Test", build_type="custom")
        build.items = [
            BuildItem(component=mb_ddr4, component_id=mb_ddr4.id, quantity=1),
            BuildItem(component=ram_ddr5, component_id=ram_ddr5.id, quantity=1),
        ]

        issues = checker.check_build(build)

        # Должна быть ошибка типа RAM
        ram_issues = [i for i in issues if i.category == "ram_type"]
        assert len(ram_issues) > 0