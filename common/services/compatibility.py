"""
Сервис проверки совместимости компонентов.
"""

from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from sqlalchemy.orm import Session

from common.models import Component, Build, BuildItem, Category


@dataclass
class CompatibilityIssue:
    """Проблема совместимости."""
    level: str  # "error" или "warning"
    category: str  # Категория проблемы
    message: str  # Описание проблемы
    components: List[int]  # ID затронутых компонентов


class CompatibilityChecker:
    """
    Проверка совместимости компонентов ПК.

    Проверяет:
    - Сокет CPU и материнской платы
    - Тип RAM и материнской платы
    - Форм-фактор материнской платы и корпуса
    - Мощность PSU
    - Длина видеокарты и корпуса
    - Высота кулера и корпуса
    - Количество слотов RAM
    - Количество слотов M.2
    """

    def __init__(self, session: Session):
        self.session = session

    def check_build(self, build: Build) -> List[CompatibilityIssue]:
        """
        Проверить совместимость всех компонентов сборки.

        Args:
            build: Сборка для проверки

        Returns:
            Список проблем совместимости
        """
        issues = []

        # Группируем компоненты по категориям
        components_by_category = self._group_by_category(build.items)

        # Получаем основные компоненты
        cpu = self._get_single(components_by_category, "CPU")
        motherboard = self._get_single(components_by_category, "Motherboard")
        gpu = self._get_single(components_by_category, "GPU")
        psu = self._get_single(components_by_category, "PSU")
        case = self._get_single(components_by_category, "Case")
        cooler = self._get_single(components_by_category, "Cooler")
        rams = components_by_category.get("RAM", [])
        ssds = components_by_category.get("SSD", [])

        # Проверка обязательных компонентов
        issues.extend(self._check_required_components(components_by_category))

        # Проверки совместимости
        if cpu and motherboard:
            issues.extend(self._check_cpu_motherboard(cpu, motherboard))

        if motherboard and rams:
            issues.extend(self._check_ram_motherboard(rams, motherboard))

        if motherboard and case:
            issues.extend(self._check_motherboard_case(motherboard, case))

        if gpu and case:
            issues.extend(self._check_gpu_case(gpu, case))

        if cooler and case:
            issues.extend(self._check_cooler_case(cooler, case))

        if cooler and cpu:
            issues.extend(self._check_cooler_cpu(cooler, cpu))

        if motherboard and ssds:
            issues.extend(self._check_m2_slots(ssds, motherboard))

        if psu:
            total_tdp = self._calculate_total_tdp(components_by_category)
            issues.extend(self._check_psu_power(psu, total_tdp))

        return issues

    def check_component_compatibility(
            self,
            build: Build,
            new_component: Component
    ) -> List[CompatibilityIssue]:
        """
        Проверить совместимость нового компонента с существующей сборкой.
        """
        # Временно добавляем компонент
        temp_item = BuildItem(
            build_id=build.id,
            component_id=new_component.id,
            component=new_component,
            quantity=1
        )
        build.items.append(temp_item)

        issues = self.check_build(build)

        # Убираем временный компонент
        build.items.remove(temp_item)

        # Фильтруем только проблемы, связанные с новым компонентом
        return [
            issue for issue in issues
            if new_component.id in issue.components
        ]

    def _group_by_category(self, items: List[BuildItem]) -> Dict[str, List[Component]]:
        """Группировка компонентов по категориям."""
        result = {}
        for item in items:
            cat_code = item.component.category.code
            if cat_code not in result:
                result[cat_code] = []
            # Добавляем компонент столько раз, сколько его quantity
            for _ in range(item.quantity):
                result[cat_code].append(item.component)
        return result

    def _get_single(self, components: Dict, category: str) -> Optional[Component]:
        """Получить единственный компонент категории."""
        items = components.get(category, [])
        return items[0] if items else None

    def _check_required_components(self, components: Dict) -> List[CompatibilityIssue]:
        """Проверка наличия обязательных компонентов."""
        issues = []
        required = ["CPU", "Motherboard", "RAM", "PSU", "Case"]

        for cat in required:
            if cat not in components or not components[cat]:
                issues.append(CompatibilityIssue(
                    level="error",
                    category="missing",
                    message=f"Отсутствует обязательный компонент: {cat}",
                    components=[]
                ))

        return issues

    def _check_cpu_motherboard(self, cpu: Component, mb: Component) -> List[CompatibilityIssue]:
        """Проверка совместимости CPU и материнской платы по сокету."""
        issues = []

        cpu_socket = cpu.get_spec("socket")
        mb_socket = mb.get_spec("socket")

        if cpu_socket and mb_socket and cpu_socket != mb_socket:
            issues.append(CompatibilityIssue(
                level="error",
                category="socket",
                message=f"Сокет процессора ({cpu_socket}) не совместим с материнской платой ({mb_socket})",
                components=[cpu.id, mb.id]
            ))

        return issues

    def _check_ram_motherboard(self, rams: List[Component], mb: Component) -> List[CompatibilityIssue]:
        """Проверка совместимости RAM и материнской платы."""
        issues = []

        mb_ram_type = mb.get_spec("ram_type")
        mb_ram_slots = mb.get_spec("ram_slots", 4)

        # Проверка типа RAM
        for ram in rams:
            ram_type = ram.get_spec("type")
            if mb_ram_type and ram_type and ram_type != mb_ram_type:
                issues.append(CompatibilityIssue(
                    level="error",
                    category="ram_type",
                    message=f"Тип памяти ({ram_type}) не совместим с материнской платой ({mb_ram_type})",
                    components=[ram.id, mb.id]
                ))

        # Проверка количества слотов
        total_modules = sum(ram.get_spec("modules", 1) for ram in rams)
        if total_modules > mb_ram_slots:
            issues.append(CompatibilityIssue(
                level="error",
                category="ram_slots",
                message=f"Слишком много модулей RAM ({total_modules}), доступно слотов: {mb_ram_slots}",
                components=[r.id for r in rams] + [mb.id]
            ))

        return issues

    def _check_motherboard_case(self, mb: Component, case: Component) -> List[CompatibilityIssue]:
        """Проверка совместимости материнской платы и корпуса по форм-фактору."""
        issues = []

        mb_form = mb.get_spec("form_factor")
        case_forms = case.get_spec("form_factor", [])

        if isinstance(case_forms, str):
            case_forms = [case_forms]

        if mb_form and case_forms and mb_form not in case_forms:
            issues.append(CompatibilityIssue(
                level="error",
                category="form_factor",
                message=f"Форм-фактор материнской платы ({mb_form}) не подходит для корпуса (поддерживает: {', '.join(case_forms)})",
                components=[mb.id, case.id]
            ))

        return issues

    def _check_gpu_case(self, gpu: Component, case: Component) -> List[CompatibilityIssue]:
        """Проверка длины видеокарты."""
        issues = []

        gpu_length = gpu.get_spec("length_mm")
        max_gpu_length = case.get_spec("max_gpu_length")

        if gpu_length and max_gpu_length and gpu_length > max_gpu_length:
            issues.append(CompatibilityIssue(
                level="error",
                category="gpu_length",
                message=f"Видеокарта ({gpu_length}мм) не поместится в корпус (макс. {max_gpu_length}мм)",
                components=[gpu.id, case.id]
            ))

        return issues

    def _check_cooler_case(self, cooler: Component, case: Component) -> List[CompatibilityIssue]:
        """Проверка высоты кулера."""
        issues = []

        cooler_height = cooler.get_spec("height_mm")
        max_height = case.get_spec("max_cooler_height")

        if cooler_height and max_height and cooler_height > max_height:
            issues.append(CompatibilityIssue(
                level="error",
                category="cooler_height",
                message=f"Кулер ({cooler_height}мм) не поместится в корпус (макс. {max_height}мм)",
                components=[cooler.id, case.id]
            ))

        return issues

    def _check_cooler_cpu(self, cooler: Component, cpu: Component) -> List[CompatibilityIssue]:
        """Проверка совместимости кулера и CPU."""
        issues = []

        cpu_socket = cpu.get_spec("socket")
        cooler_sockets = cooler.get_spec("socket", [])

        if isinstance(cooler_sockets, str):
            cooler_sockets = [cooler_sockets]

        if cpu_socket and cooler_sockets and cpu_socket not in cooler_sockets:
            issues.append(CompatibilityIssue(
                level="error",
                category="cooler_socket",
                message=f"Кулер не поддерживает сокет {cpu_socket}",
                components=[cooler.id, cpu.id]
            ))

        # Проверка TDP
        cpu_tdp = cpu.get_spec("tdp", 0)
        cooler_tdp = cooler.get_spec("tdp_rating", 0)

        if cpu_tdp and cooler_tdp and cpu_tdp > cooler_tdp:
            issues.append(CompatibilityIssue(
                level="warning",
                category="cooler_tdp",
                message=f"TDP процессора ({cpu_tdp}W) превышает возможности кулера ({cooler_tdp}W)",
                components=[cooler.id, cpu.id]
            ))

        return issues

    def _check_m2_slots(self, ssds: List[Component], mb: Component) -> List[CompatibilityIssue]:
        """Проверка количества M.2 слотов."""
        issues = []

        m2_slots = mb.get_spec("m2_slots", 0)
        m2_ssds = [s for s in ssds if s.get_spec("form_factor") == "M.2"]

        if len(m2_ssds) > m2_slots:
            issues.append(CompatibilityIssue(
                level="error",
                category="m2_slots",
                message=f"Слишком много M.2 накопителей ({len(m2_ssds)}), доступно слотов: {m2_slots}",
                components=[s.id for s in m2_ssds] + [mb.id]
            ))

        return issues

    def _calculate_total_tdp(self, components: Dict) -> int:
        """Расчёт общего энергопотребления."""
        total = 0

        for cat, items in components.items():
            for comp in items:
                tdp = comp.get_spec("tdp", 0)
                total += tdp

        # Добавляем запас на остальные компоненты
        total += 50  # RAM, SSD, вентиляторы и т.д.

        return total

    def _check_psu_power(self, psu: Component, total_tdp: int) -> List[CompatibilityIssue]:
        """Проверка мощности блока питания."""
        issues = []

        psu_wattage = psu.get_spec("wattage", 0)

        # Рекомендуется запас 20-30%
        recommended = int(total_tdp * 1.25)

        if psu_wattage < total_tdp:
            issues.append(CompatibilityIssue(
                level="error",
                category="psu_power",
                message=f"Мощности БП ({psu_wattage}W) недостаточно для системы ({total_tdp}W)",
                components=[psu.id]
            ))
        elif psu_wattage < recommended:
            issues.append(CompatibilityIssue(
                level="warning",
                category="psu_power",
                message=f"Рекомендуется БП мощнее ({recommended}W) для запаса",
                components=[psu.id]
            ))

        return issues