"""
Интеграционные тесты полного цикла заказа.
"""

import pytest
from common.services.build_service import BuildService
from common.services.order_service import OrderService
from common.models import Build, Order, Component


class TestOrderFlow:
    """Тесты полного цикла заказа."""

    def test_complete_order_flow(self, db_session, test_user, components_dict):
        """
        Тест полного цикла:
        1. Создание сборки
        2. Добавление компонентов
        3. Проверка совместимости
        4. Создание заказа
        5. Проверка списания со склада
        """
        build_service = BuildService(db_session)
        order_service = OrderService(db_session)

        # 1. Создаём сборку
        build = build_service.create_build(
            user_id=test_user.id,
            name="Тестовая сборка",
            build_type="gaming"
        )
        assert build.id is not None

        # 2. Добавляем компоненты
        # Выбираем совместимые (Intel CPU + Intel MB + DDR4 RAM)
        cpu = next(c for c in components_dict["CPU"] if "i5-12400F" in c.name)
        mb = next(c for c in components_dict["Motherboard"] if "LGA1700" in str(c.specs.get("socket", "")))
        ram = next(c for c in components_dict["RAM"] if c.specs.get("type") == "DDR4")
        gpu = components_dict["GPU"][0]
        ssd = components_dict["SSD"][0]
        psu = components_dict["PSU"][0]
        case = components_dict["Case"][0]

        initial_stocks = {
            cpu.id: cpu.stock,
            mb.id: mb.stock,
            ram.id: ram.stock,
            gpu.id: gpu.stock,
            ssd.id: ssd.stock,
            psu.id: psu.stock,
            case.id: case.stock,
        }

        build_service.add_component(build.id, cpu.id)
        build_service.add_component(build.id, mb.id)
        build_service.add_component(build.id, ram.id)
        build_service.add_component(build.id, gpu.id)
        build_service.add_component(build.id, ssd.id)
        build_service.add_component(build.id, psu.id)
        build_service.add_component(build.id, case.id)

        # Обновляем сборку из БД
        db_session.refresh(build)

        # 3. Проверяем статус сборки
        assert build.is_complete == True
        assert build.total_price > 0

        # 4. Создаём заказ
        order = order_service.create_order_from_build(
            build_id=build.id,
            user_id=test_user.id,
            shipping_address="Тестовый адрес"
        )

        assert order.id is not None
        assert order.order_number is not None
        assert order.status == "pending"
        assert order.total_price > 0
        assert len(order.items) == 7

        # 5. Проверяем списание со склада
        for comp_id, initial_stock in initial_stocks.items():
            component = db_session.get(Component, comp_id)
            assert component.stock == initial_stock - 1

    def test_order_restores_stock_on_cancel(self, db_session, test_user, components_dict):
        """При отмене заказа товары возвращаются на склад."""
        build_service = BuildService(db_session)
        order_service = OrderService(db_session)

        # Создаём сборку
        build = build_service.create_build(
            user_id=test_user.id,
            name="Тест отмены",
            build_type="office"
        )

        # Добавляем минимум компонентов
        cpu = components_dict["CPU"][0]
        mb = next(c for c in components_dict["Motherboard"] if c.specs.get("socket") == cpu.specs.get("socket"))
        ram = next(c for c in components_dict["RAM"] if c.specs.get("type") == mb.specs.get("ram_type"))
        ssd = components_dict["SSD"][0]
        psu = components_dict["PSU"][0]
        case = components_dict["Case"][0]

        initial_cpu_stock = cpu.stock

        build_service.add_component(build.id, cpu.id)
        build_service.add_component(build.id, mb.id)
        build_service.add_component(build.id, ram.id)
        build_service.add_component(build.id, ssd.id)
        build_service.add_component(build.id, psu.id)
        build_service.add_component(build.id, case.id)

        db_session.refresh(build)

        # Создаём заказ
        order = order_service.create_order_from_build(
            build_id=build.id,
            user_id=test_user.id
        )

        # Проверяем, что склад уменьшился
        db_session.refresh(cpu)
        assert cpu.stock == initial_cpu_stock - 1

        # Отменяем заказ
        order_service.cancel_order(order.id, test_user.id, "Тестовая отмена")

        # Проверяем, что склад восстановился
        db_session.refresh(cpu)
        assert cpu.stock == initial_cpu_stock

    def test_order_prevents_overselling(self, db_session, test_user, components_dict):
        """Система предотвращает продажу товара без наличия."""
        build_service = BuildService(db_session)

        build = build_service.create_build(
            user_id=test_user.id,
            name="Тест overselling"
        )

        # Пытаемся добавить товар без наличия
        out_of_stock = db_session.query(Component).filter_by(stock=0).first()

        if out_of_stock:
            with pytest.raises(ValueError, match="Недостаточно товара"):
                build_service.add_component(build.id, out_of_stock.id)

    def test_order_status_transitions(self, db_session, test_user, components_dict):
        """Тест переходов статусов заказа."""
        build_service = BuildService(db_session)
        order_service = OrderService(db_session)

        # Создаём полную сборку и заказ
        build = build_service.create_build(user_id=test_user.id, name="Тест статусов")

        cpu = components_dict["CPU"][0]
        mb = next(c for c in components_dict["Motherboard"] if c.specs.get("socket") == cpu.specs.get("socket"))
        ram = next(c for c in components_dict["RAM"] if c.specs.get("type") == mb.specs.get("ram_type"))

        for comp_id in [cpu.id, mb.id, ram.id,
                        components_dict["SSD"][0].id,
                        components_dict["PSU"][0].id,
                        components_dict["Case"][0].id]:
            build_service.add_component(build.id, comp_id)

        db_session.refresh(build)
        order = order_service.create_order_from_build(build.id, test_user.id)

        # Проверяем начальный статус
        assert order.status == "pending"

        # Переход pending -> confirmed
        order = order_service.update_status(order.id, "confirmed", test_user.id)
        assert order.status == "confirmed"

        # Переход confirmed -> paid
        order = order_service.update_status(order.id, "paid", test_user.id)
        assert order.status == "paid"

        # Недопустимый переход paid -> pending
        with pytest.raises(ValueError, match="Недопустимый переход"):
            order_service.update_status(order.id, "pending", test_user.id)