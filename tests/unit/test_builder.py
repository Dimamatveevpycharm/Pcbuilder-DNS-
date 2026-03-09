"""
Тесты паттерна Builder.
"""

import pytest
from common.services.builder import ConcretePCBuilder, Director, BuildResult


class TestPCBuilder:
    """Тесты для PCBuilder."""

    def test_builder_creates_empty_result(self, db_session):
        """Строитель создаёт пустой результат."""
        builder = ConcretePCBuilder(db_session)
        result = builder.get_result()

        assert isinstance(result, BuildResult)
        assert result.total_price == 0
        assert len(result.items) == 0

    def test_builder_adds_component(self, db_session, components_dict):
        """Строитель добавляет компонент."""
        builder = ConcretePCBuilder(db_session)
        cpu = components_dict["CPU"][0]

        builder.add_component(cpu.id)
        result = builder.get_result()

        assert "CPU" in result.items
        assert result.total_price == cpu.price

    def test_builder_calculates_total_price(self, db_session, components_dict):
        """Строитель правильно считает цену."""
        builder = ConcretePCBuilder(db_session)

        cpu = components_dict["CPU"][0]
        ram = components_dict["RAM"][0]

        builder.add_component(cpu.id)
        builder.add_component(ram.id)

        result = builder.get_result()
        expected = cpu.price + ram.price

        assert result.total_price == expected

    def test_builder_refuses_out_of_stock(self, db_session):
        """Строитель отказывается добавлять товар без наличия."""
        builder = ConcretePCBuilder(db_session)

        # i9-13900K имеет stock=0
        from common.models import Component
        out_of_stock = db_session.query(Component).filter_by(name="Intel Core i9-13900K").first()

        with pytest.raises(ValueError, match="Недостаточно товара"):
            builder.add_component(out_of_stock.id)

    def test_builder_refuses_nonexistent_component(self, db_session):
        """Строитель отказывается добавлять несуществующий компонент."""
        builder = ConcretePCBuilder(db_session)

        with pytest.raises(ValueError, match="не найден"):
            builder.add_component(99999)

    def test_builder_replaces_single_category_component(self, db_session, components_dict):
        """Строитель заменяет компонент в категории без множественного выбора."""
        builder = ConcretePCBuilder(db_session)

        cpu1 = components_dict["CPU"][0]
        cpu2 = components_dict["CPU"][1]

        builder.add_component(cpu1.id)
        builder.add_component(cpu2.id)

        result = builder.get_result()

        # Должен остаться только второй CPU
        assert len(result.items["CPU"]) == 1
        assert result.items["CPU"][0][0].id == cpu2.id
        assert result.total_price == cpu2.price

    def test_builder_allows_multiple_ram(self, db_session, components_dict):
        """Строитель позволяет добавить несколько модулей RAM."""
        builder = ConcretePCBuilder(db_session)

        ram = components_dict["RAM"][0]

        builder.add_component(ram.id, quantity=2)
        result = builder.get_result()

        assert "RAM" in result.items
        assert result.items["RAM"][0][1] == 2
        assert result.total_price == ram.price * 2

    def test_builder_reset(self, db_session, components_dict):
        """Метод reset очищает сборку."""
        builder = ConcretePCBuilder(db_session)
        cpu = components_dict["CPU"][0]

        builder.add_component(cpu.id)
        builder.reset()

        result = builder.get_result()
        assert result.total_price == 0
        assert len(result.items) == 0

    def test_builder_fluent_interface(self, db_session, components_dict):
        """Строитель поддерживает цепочку вызовов."""
        builder = ConcretePCBuilder(db_session)

        cpu = components_dict["CPU"][0]
        ram = components_dict["RAM"][0]

        result = (
            builder
            .add_component(cpu.id)
            .add_component(ram.id)
            .get_result()
        )

        assert len(result.items) == 2


class TestDirector:
    """Тесты для Director."""

    def test_director_builds_custom_pc(self, db_session, components_dict):
        """Director собирает ПК по пользовательской конфигурации."""
        builder = ConcretePCBuilder(db_session)
        director = Director(builder, db_session)

        config = {
            "CPU": [{"id": components_dict["CPU"][0].id, "quantity": 1}],
            "Motherboard": [{"id": components_dict["Motherboard"][0].id, "quantity": 1}],
            "RAM": [{"id": components_dict["RAM"][0].id, "quantity": 1}],
            "SSD": [{"id": components_dict["SSD"][0].id, "quantity": 1}],
            "PSU": [{"id": components_dict["PSU"][0].id, "quantity": 1}],
            "Case": [{"id": components_dict["Case"][0].id, "quantity": 1}],
        }

        result = director.build_custom(config)

        assert len(result.items) >= 6
        assert result.total_price > 0

    def test_director_validates_build(self, db_session, components_dict):
        """Director проверяет сборку на совместимость."""
        builder = ConcretePCBuilder(db_session)
        director = Director(builder, db_session)

        config = {
            "CPU": [{"id": components_dict["CPU"][0].id, "quantity": 1}],
            "RAM": [{"id": components_dict["RAM"][0].id, "quantity": 1}],
        }

        result = director.build_custom(config)

        # Должны быть ошибки - не хватает обязательных компонентов
        assert len(result.issues) > 0