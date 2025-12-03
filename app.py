import sys
import requests
import json
import re
import os
from datetime import datetime
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *

BASE = "https://world.openfoodfacts.org"
HEADERS = {
    "User-Agent": "Darcons-Trade-CalorieFetcher/1.0 (+https://darcons-trade.example)"
}

# Локальный кэш популярных продуктов для России
LOCAL_PRODUCTS_DATABASE = {
    # Молочные продукты
    "творог 5%": {
        "code": "000000000001",
        "product_name": "Творог 5%",
        "brands": "Простоквашино",
        "quantity": "200 г",
        "nutriments": {
            "energy-kcal_100g": 121,
            "proteins_100g": 16.0,
            "fat_100g": 5.0,
            "carbohydrates_100g": 3.0
        }
    },
    "творог 9%": {
        "code": "000000000002",
        "product_name": "Творог 9%",
        "brands": "Домик в деревне",
        "quantity": "250 г",
        "nutriments": {
            "energy-kcal_100g": 156,
            "proteins_100g": 16.0,
            "fat_100g": 9.0,
            "carbohydrates_100g": 3.0
        }
    },
    "молоко 3.2%": {
        "code": "000000000003",
        "product_name": "Молоко 3.2%",
        "brands": "Простоквашино",
        "quantity": "1 л",
        "nutriments": {
            "energy-kcal_100g": 60,
            "proteins_100g": 3.0,
            "fat_100g": 3.2,
            "carbohydrates_100g": 4.7
        }
    },
    "сыр творожный сливочный": {
        "code": "000000000004",
        "product_name": "Сыр творожный сливочный",
        "brands": "Hochland",
        "quantity": "140 г",
        "nutriments": {
            "energy-kcal_100g": 317,
            "proteins_100g": 6.0,
            "fat_100g": 31.0,
            "carbohydrates_100g": 2.0
        }
    },
    "шоколад молочный": {
        "code": "000000000005",
        "product_name": "Шоколад молочный",
        "brands": "Alpen Gold",
        "quantity": "90 г",
        "nutriments": {
            "energy-kcal_100g": 550,
            "proteins_100g": 7.0,
            "fat_100g": 34.0,
            "carbohydrates_100g": 53.0
        }
    },
    # Напитки
    "coca-cola": {
        "code": "5449000000996",
        "product_name": "Coca-Cola Original Taste",
        "brands": "Coca-Cola",
        "quantity": "0.33 л",
        "nutriments": {
            "energy-kcal_100g": 42,
            "proteins_100g": 0.0,
            "fat_100g": 0.0,
            "carbohydrates_100g": 10.6
        }
    },
    "пепси": {
        "code": "4607065000017",
        "product_name": "Pepsi",
        "brands": "PepsiCo",
        "quantity": "0.33 л",
        "nutriments": {
            "energy-kcal_100g": 42,
            "proteins_100g": 0.0,
            "fat_100g": 0.0,
            "carbohydrates_100g": 11.0
        }
    },
    "вода": {
        "code": "000000000006",
        "product_name": "Вода питьевая",
        "brands": "Aqua Minerale",
        "quantity": "0.5 л",
        "nutriments": {
            "energy-kcal_100g": 0,
            "proteins_100g": 0.0,
            "fat_100g": 0.0,
            "carbohydrates_100g": 0.0
        }
    },
    # Хлебобулочные
    "хлеб белый": {
        "code": "000000000007",
        "product_name": "Хлеб белый нарезной",
        "brands": "Хлебный дом",
        "quantity": "400 г",
        "nutriments": {
            "energy-kcal_100g": 265,
            "proteins_100g": 7.5,
            "fat_100g": 3.5,
            "carbohydrates_100g": 49.0
        }
    },
    # Фрукты
    "яблоки": {
        "code": "000000000008",
        "product_name": "Яблоки",
        "brands": "",
        "quantity": "1 кг",
        "nutriments": {
            "energy-kcal_100g": 52,
            "proteins_100g": 0.3,
            "fat_100g": 0.2,
            "carbohydrates_100g": 14.0
        }
    },
    "бананы": {
        "code": "000000000009",
        "product_name": "Бананы",
        "brands": "",
        "quantity": "1 кг",
        "nutriments": {
            "energy-kcal_100g": 89,
            "proteins_100g": 1.1,
            "fat_100g": 0.3,
            "carbohydrates_100g": 23.0
        }
    }
}

# Дополнительные синонимы для поиска
PRODUCT_SYNONYMS = {
    "кола": "coca-cola",
    "кока кола": "coca-cola",
    "cocacola": "coca-cola",
    "пепси-кола": "пепси",
    "пепси кола": "пепси",
    "творог": "творог 5%",
    "творожок": "творог 5%",
    "шоколад": "шоколад молочный",
    "молочный шоколад": "шоколад молочный",
    "сыр": "сыр творожный сливочный",
    "творожный сыр": "сыр творожный сливочный",
    "вода питьевая": "вода",
    "минералка": "вода",
    "молоко": "молоко 3.2%",
    "яблоко": "яблоки",
    "банан": "бананы",
    "хлеб": "хлеб белый"
}


def normalize_query(query):
    """Нормализует поисковый запрос"""
    query = query.lower().strip()

    # Удаляем лишние слова
    remove_words = ['оригинальный', 'original', 'taste', 'вкус', 'классический',
                    'натуральный', 'питьевой', 'пастеризованное', 'питьевая']

    for word in remove_words:
        query = query.replace(word, '')

    # Убираем лишние пробелы
    query = re.sub(r'\s+', ' ', query).strip()

    # Проверяем синонимы
    if query in PRODUCT_SYNONYMS:
        return PRODUCT_SYNONYMS[query]

    return query


def search_local_database(query):
    """Поиск в локальной базе данных"""
    normalized = normalize_query(query)

    # Прямой поиск
    if normalized in LOCAL_PRODUCTS_DATABASE:
        return [LOCAL_PRODUCTS_DATABASE[normalized].copy()]

    # Поиск по частичному совпадению
    results = []
    for key, product in LOCAL_PRODUCTS_DATABASE.items():
        if normalized in key or any(word in key for word in normalized.split()):
            results.append(product.copy())

    return results[:3]  # Возвращаем не более 3 результатов


def get_product_by_barcode(barcode: str, fields=None, lang="ru", country="ru") -> dict:
    """Получение продукта по штрихкоду"""
    if fields is None:
        fields = "code,product_name,nutriments,brands,quantity,serving_size,categories"

    # Сначала проверяем локальную базу
    for product in LOCAL_PRODUCTS_DATABASE.values():
        if str(product.get('code')) == str(barcode):
            return {"product": product}

    # Если нет в локальной базе, ищем в OpenFoodFacts
    url = f"{BASE}/api/v2/product/{barcode}"
    params = {"fields": fields, "lc": lang, "cc": country}

    try:
        r = requests.get(url, headers=HEADERS, params=params, timeout=10)
        r.raise_for_status()
        return r.json()
    except:
        return {"product": None}


def smart_search_products(query: str, page_size=10, lang="ru", country="ru") -> dict:
    """
    Умный поиск продуктов - сначала в локальной базе, потом в OpenFoodFacts
    """
    # Сначала ищем в локальной базе
    local_results = search_local_database(query)

    if local_results:
        return {"products": local_results}

    # Если в локальной базе не нашли, ищем в OpenFoodFacts
    fields = "code,product_name,brands,nutriments,quantity,serving_size,categories,product_name_ru"
    url = f"{BASE}/api/v2/search"

    # Улучшенный поиск для OpenFoodFacts
    search_variants = [
        f'"{query}"',
        query,
        normalize_query(query),
        ' '.join([word for word in query.split() if len(word) > 2])
    ]

    for search_terms in search_variants:
        if not search_terms.strip():
            continue

        params = {
            "search_terms": search_terms,
            "fields": fields,
            "page_size": page_size,
            "lc": lang,
            "cc": country,
            "sort_by": "unique_scans_n",
            "json": 1,
        }

        try:
            r = requests.get(url, headers=HEADERS, params=params, timeout=15)
            r.raise_for_status()
            result = r.json()

            if result.get("products"):
                # Фильтруем результаты
                filtered = []
                for product in result["products"]:
                    # Проверяем, есть ли хоть какие-то данные о питательности
                    if product.get('nutriments'):
                        # Проверяем, что продукт имеет название и не пустой
                        if product.get('product_name') or product.get('product_name_ru'):
                            filtered.append(product)

                if filtered:
                    result["products"] = filtered[:3]
                    return result
        except:
            continue

    return {"products": []}


def extract_kcal(nutriments: dict) -> dict:
    """Извлекает калорийность и БЖУ"""
    if not nutriments:
        return {}

    get = nutriments.get
    data = {
        "kcal_100g": get("energy-kcal_100g") or get("energy-kcal_value"),
        "protein_100g": get("proteins_100g"),
        "fat_100g": get("fat_100g"),
        "carbs_100g": get("carbohydrates_100g"),
        "kcal_serving": get("energy-kcal_serving"),
        "protein_serving": get("proteins_serving"),
        "fat_serving": get("fat_serving"),
        "carbs_serving": get("carbohydrates_serving"),
    }
    return {k: v for k, v in data.items() if v is not None}


class NutritionInfoWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()

        title = QLabel("Питательная ценность на 100г")
        title.setStyleSheet("font-weight: bold; font-size: 14px; margin-bottom: 10px;")
        layout.addWidget(title)

        self.table = QTableWidget()
        self.table.setColumnCount(2)
        self.table.setHorizontalHeaderLabels(["Параметр", "Значение"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.setMaximumHeight(150)

        layout.addWidget(self.table)
        self.setLayout(layout)

    def update_info(self, nutrition_data):
        self.table.setRowCount(0)

        if not nutrition_data:
            self.table.setRowCount(1)
            self.table.setItem(0, 0, QTableWidgetItem("Нет данных о питательности"))
            self.table.setSpan(0, 0, 1, 2)
            return

        rows = []
        if nutrition_data.get('kcal_100g') is not None:
            rows.append(("Калории", f"{nutrition_data['kcal_100g']} ккал"))
        if nutrition_data.get('protein_100g') is not None:
            rows.append(("Белки", f"{nutrition_data['protein_100g']} г"))
        if nutrition_data.get('fat_100g') is not None:
            rows.append(("Жиры", f"{nutrition_data['fat_100g']} г"))
        if nutrition_data.get('carbs_100g') is not None:
            rows.append(("Углеводы", f"{nutrition_data['carbs_100g']} г"))

        if not rows:
            self.table.setRowCount(1)
            self.table.setItem(0, 0, QTableWidgetItem("Нет данных о питательности"))
            self.table.setSpan(0, 0, 1, 2)
            return

        self.table.setRowCount(len(rows))

        for i, (param, value) in enumerate(rows):
            self.table.setItem(i, 0, QTableWidgetItem(param))
            self.table.setItem(i, 1, QTableWidgetItem(value))


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.current_product = None
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("Поиск калорийности продуктов")
        self.setGeometry(100, 100, 500, 500)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)

        # Заголовок
        title_label = QLabel("Поиск калорийности продуктов")
        title_label.setStyleSheet("font-size: 18px; font-weight: bold;")
        main_layout.addWidget(title_label)

        # Поле поиска
        search_layout = QHBoxLayout()

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Введите название или штрихкод продукта")
        self.search_input.setStyleSheet("padding: 8px; font-size: 14px;")
        self.search_input.returnPressed.connect(self.on_search)

        self.search_btn = QPushButton("Найти")
        self.search_btn.setMinimumWidth(80)
        self.search_btn.clicked.connect(self.on_search)

        search_layout.addWidget(self.search_input)
        search_layout.addWidget(self.search_btn)
        main_layout.addLayout(search_layout)

        # Разделитель
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setFrameShadow(QFrame.Sunken)
        main_layout.addWidget(line)

        # Информация о продукте
        product_group = QGroupBox("Информация о продукте")
        product_layout = QVBoxLayout()

        self.product_name_label = QLabel("—")
        self.product_name_label.setStyleSheet("font-size: 16px; font-weight: bold;")
        self.product_name_label.setWordWrap(True)

        self.product_details_label = QLabel("—")
        self.product_details_label.setStyleSheet("color: #555;")
        self.product_details_label.setWordWrap(True)

        product_layout.addWidget(self.product_name_label)
        product_layout.addWidget(self.product_details_label)
        product_group.setLayout(product_layout)
        main_layout.addWidget(product_group)

        # Информация о питательности
        self.nutrition_widget = NutritionInfoWidget()
        main_layout.addWidget(self.nutrition_widget)

        main_layout.addStretch()

        # Статус бар (скроем, но оставим для внутренних сообщений)
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.hide()  # Скрываем статус бар

    def on_search(self):
        query = self.search_input.text().strip()
        if not query:
            QMessageBox.warning(self, "Ошибка", "Введите поисковый запрос")
            return

        self.clear_results()

        try:
            # Проверяем, является ли запрос штрихкодом
            if query.isdigit() and len(query) >= 8:
                self.search_by_barcode(query)
            else:
                self.search_by_name(query)

        except requests.exceptions.RequestException as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка сети: {str(e)}")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Произошла ошибка: {str(e)}")

    def search_by_barcode(self, barcode):
        try:
            result = get_product_by_barcode(barcode)

            if result.get("product"):
                product = result["product"]
                self.current_product = product
                self.show_product_details(product)
            else:
                QMessageBox.information(self, "Результат",
                                        f"Продукт со штрихкодом {barcode} не найден.\n"
                                        "Попробуйте поиск по названию.")

        except Exception as e:
            raise e

    def search_by_name(self, query):
        try:
            result = smart_search_products(query)
            products = result.get("products", [])

            if not products:
                self.show_suggestions(query)
                return

            # Берем первый (самый релевантный) продукт
            best_product = products[0]
            self.current_product = best_product

            # Показываем информацию о продукте
            self.show_product_details(best_product)

        except Exception as e:
            raise e

    def show_suggestions(self, query):
        """Показывает предложения по улучшению поиска"""
        suggestions = [
            "Используйте точные названия: 'Coca-Cola', 'Творог 5%'",
            "Для точного поиска используйте штрихкод",
            "Уточните бренд: 'Alpen Gold шоколад'",
            "Используйте простые названия: 'яблоки', 'молоко', 'хлеб'"
        ]

        msg = QMessageBox(self)
        msg.setIcon(QMessageBox.Information)
        msg.setWindowTitle("Продукт не найден")
        msg.setText(f"По запросу '{query}' ничего не найдено.\n\nСоветы:\n" + "\n".join(suggestions))
        msg.exec_()

    def show_product_details(self, product):
        product_name = product.get('product_name', 'Не указано')
        self.product_name_label.setText(product_name)

        details = []
        if product.get('brands'):
            details.append(f"Бренд: {product['brands']}")
        if product.get('code') and str(product['code']).isdigit() and len(str(product['code'])) >= 8:
            details.append(f"Код: {product['code']}")
        if product.get('quantity'):
            details.append(f"Количество: {product['quantity']}")

        self.product_details_label.setText(" | ".join(details) if details else "—")

        # Информация о питательности
        nutrition_data = extract_kcal(product.get('nutriments', {}))
        self.nutrition_widget.update_info(nutrition_data)

    def clear_results(self):
        self.current_product = None
        self.product_name_label.setText("—")
        self.product_details_label.setText("—")
        self.nutrition_widget.update_info(None)


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    window = MainWindow()
    window.show()

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()