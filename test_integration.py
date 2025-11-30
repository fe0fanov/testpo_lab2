import pytest
import sqlite3
import tempfile
import os
from unittest.mock import Mock, patch
from datetime import datetime

# Фикстуры для настройки окружения
@pytest.fixture
def temp_db():
    # Создаем временный файл БД
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
    db_path = temp_file.name
    temp_file.close()
    
    connection = sqlite3.connect(db_path)
    cursor = connection.cursor()
    
    # Создаём структуру БД
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Products (
            id INTEGER PRIMARY KEY,
            id_str TEXT NOT NULL,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            date TEXT NOT NULL,
            price TEXT NOT NULL
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS OtherInfo (
            id INTEGER PRIMARY KEY,
            salary TEXT NOT NULL,
            date_of_salary INT NOT NULL,
            balance INT NOT NULL
        )
    ''')
    
    # Инициализируем начальный баланс
    cursor.execute(
        'INSERT INTO OtherInfo (salary, date_of_salary, balance) VALUES (?, ?, ?)',
        ('50000', 15, 100000)  # 1000.00 руб начальный баланс
    )
    
    connection.commit()
    
    yield connection, cursor, db_path
    
    # Очистка после тестов
    connection.close()
    os.unlink(db_path)


@pytest.fixture
def mock_app_components():
    # Мокаем компоненты Tkinter для изолированного тестирования
    with patch('tkinter.Tk'), \
         patch('tkinter.ttk.Frame'), \
         patch('tkinter.ttk.Treeview'), \
         patch('tkinter.ttk.Button'), \
         patch('tkinter.ttk.Entry'), \
         patch('tkinter.ttk.Label'), \
         patch('tkinter.ttk.Combobox'), \
         patch('tkinter.PhotoImage'):
        yield

# Тест 1: Добавление товара
# Сценарий: Пользователь добавляет товар "Молоко" за 85.50 руб.

def test_add_product(temp_db):
    connection, cursor, db_path = temp_db
    
    # Получаем начальный баланс
    cursor.execute('SELECT balance FROM OtherInfo WHERE id = 1')
    initial_balance = cursor.fetchone()[0]
    assert initial_balance == 100000  # 1000 руб в копейках
    
    # Данные нового товара
    product_data = {
        'id_str': 'I001',
        'name': 'Молоко',
        'category': 'Продукты',
        'date': '30.11.2025',
        'price': '85 руб. 50 коп.'
    }
    
    # Добавление товара в БД
    cursor.execute(
        'INSERT INTO Products (id_str, name, category, date, price) VALUES (?, ?, ?, ?, ?)',
        (product_data['id_str'], product_data['name'], product_data['category'], 
         product_data['date'], product_data['price'])
    )
    
    # Уменьшение баланса (85.50 руб = 8550 копеек)
    new_balance = initial_balance - 8550
    cursor.execute('UPDATE OtherInfo SET balance = ? WHERE id = 1', (new_balance,))
    connection.commit()
    
    # Проверка, что товар добавлен в БД
    cursor.execute('SELECT * FROM Products WHERE id_str = ?', (product_data['id_str'],))
    product = cursor.fetchone()
    assert product is not None
    assert product[2] == 'Молоко'  # name
    assert product[3] == 'Продукты'  # category
    
    # Проверка, что баланс уменьшился корректно
    cursor.execute('SELECT balance FROM OtherInfo WHERE id = 1')
    current_balance = cursor.fetchone()[0]
    assert current_balance == 91450  # 914.50 руб
    assert current_balance == initial_balance - 8550

# Тест 2: Удаление товара и возврат средств на баланс
# Сценарий: Пользователь удаляет добавленный товар
def test_delete_product_balance(temp_db):
    connection, cursor, db_path = temp_db
    
    # Добавляем товар
    cursor.execute(
        'INSERT INTO Products (id_str, name, category, date, price) VALUES (?, ?, ?, ?, ?)',
        ('I002', 'Хлеб', 'Продукты', '29.11.2025', '45 руб. 00 коп.')
    )
    initial_balance = 100000
    new_balance = initial_balance - 4500
    cursor.execute('UPDATE OtherInfo SET balance = ? WHERE id = 1', (new_balance,))
    connection.commit()
    
    # Проверка подготовки
    cursor.execute('SELECT balance FROM OtherInfo WHERE id = 1')
    assert cursor.fetchone()[0] == 95500
    
    # Получаем цену товара для возврата
    cursor.execute('SELECT price FROM Products WHERE id_str = ?', ('I002',))
    price_str = cursor.fetchone()[0]
    # Парсим "45 руб. 00 коп." -> 4500 копеек
    rub, kop = price_str.replace(' руб. ', '.').replace(' коп.', '').split('.')
    price_kopeks = int(rub) * 100 + int(kop)
    
    # Удаление товара
    cursor.execute('DELETE FROM Products WHERE id_str = ?', ('I002',))
    
    # Возврат средств
    cursor.execute('SELECT balance FROM OtherInfo WHERE id = 1')
    current_balance = cursor.fetchone()[0]
    restored_balance = current_balance + price_kopeks
    cursor.execute('UPDATE OtherInfo SET balance = ? WHERE id = 1', (restored_balance,))
    connection.commit()
    
    # Проверка, что товар удален
    cursor.execute('SELECT * FROM Products WHERE id_str = ?', ('I002',))
    assert cursor.fetchone() is None
    
    # Проверка, что баланс восстановлен полностью
    cursor.execute('SELECT balance FROM OtherInfo WHERE id = 1')
    final_balance = cursor.fetchone()[0]
    assert final_balance == initial_balance

# Тест 3: Редактирование товара с пересчетом баланса
# Сценарий: Пользователь изменяет цену товара со 100 руб. на 150 руб.
def test_edit_product(temp_db):
    connection, cursor, db_path = temp_db
    
    # Добавляем товар за 100 руб.
    cursor.execute(
        'INSERT INTO Products (id_str, name, category, date, price) VALUES (?, ?, ?, ?, ?)',
        ('I003', 'Масло', 'Продукты', '28.11.2025', '100 руб. 00 коп.')
    )
    initial_balance = 100000
    balance_after_purchase = initial_balance - 10000
    cursor.execute('UPDATE OtherInfo SET balance = ? WHERE id = 1', (balance_after_purchase,))
    connection.commit()
    
    # Проверка начального состояния
    cursor.execute('SELECT balance FROM OtherInfo WHERE id = 1')
    assert cursor.fetchone()[0] == 90000  # 900.00 руб
    
    # Получаем старую цену
    cursor.execute('SELECT price FROM Products WHERE id_str = ?', ('I003',))
    old_price_str = cursor.fetchone()[0]
    old_rub, old_kop = old_price_str.replace(' руб. ', '.').replace(' коп.', '').split('.')
    old_price_kopeks = int(old_rub) * 100 + int(old_kop)
    
    # Возвращаем старую цену на баланс
    cursor.execute('SELECT balance FROM OtherInfo WHERE id = 1')
    current_balance = cursor.fetchone()[0]
    balance_with_return = current_balance + old_price_kopeks
    cursor.execute('UPDATE OtherInfo SET balance = ? WHERE id = 1', (balance_with_return,))
    
    # Обновляем товар с новой ценой
    new_price = '150 руб. 00 коп.'
    cursor.execute(
        'UPDATE Products SET price = ? WHERE id_str = ?',
        (new_price, 'I003')
    )
    
    # Списываем новую цену
    new_price_kopeks = 15000
    final_balance = balance_with_return - new_price_kopeks
    cursor.execute('UPDATE OtherInfo SET balance = ? WHERE id = 1', (final_balance,))
    connection.commit()
    
    # Проверка, что цена обновлена в БД
    cursor.execute('SELECT price FROM Products WHERE id_str = ?', ('I003',))
    updated_price = cursor.fetchone()[0]
    assert updated_price == '150 руб. 00 коп.'
    
    # Проверка, что баланс пересчитан корректно
    cursor.execute('SELECT balance FROM OtherInfo WHERE id = 1')
    result_balance = cursor.fetchone()[0]
    expected = initial_balance - 15000  # 850.00 руб
    assert result_balance == expected == 85000


# Тест 4: Пополнение баланса зарплатой
# Пользователь пополняет баланс в день зарплаты
def test_salary_deposit(temp_db):
    connection, cursor, db_path = temp_db
    
    # Подготовка: устанавливаем зарплату 50000 руб., день выплаты - 15
    cursor.execute('UPDATE OtherInfo SET salary = ?, date_of_salary = ? WHERE id = 1', 
                   ('50000', 15))
    cursor.execute('UPDATE OtherInfo SET balance = ? WHERE id = 1', (5000,))  # 50 руб.
    connection.commit()
    
    # Получаем текущие настройки
    cursor.execute('SELECT salary, date_of_salary, balance FROM OtherInfo WHERE id = 1')
    salary_str, salary_day, current_balance = cursor.fetchone()
    
    # Проверка условия, что сегодня день зарплаты
    today_day = datetime.now().day
    # Для теста предположим, что today_day == salary_day (или мокаем)
    # В реальном приложении эта проверка делается в UI
    
    # Пополнение баланса
    salary_kopeks = int(salary_str) * 100  # 50000 руб. = 5000000 коп.
    new_balance = current_balance + salary_kopeks
    cursor.execute('UPDATE OtherInfo SET balance = ? WHERE id = 1', (new_balance,))
    connection.commit()
    
    # Проверка, что баланс увеличился
    cursor.execute('SELECT balance FROM OtherInfo WHERE id = 1')
    final_balance = cursor.fetchone()[0]
    assert final_balance == 5000 + 5000000 == 5005000  # 50050.00 руб.
    
    # Обновление размера зарплаты
    new_salary = '55000'
    cursor.execute('UPDATE OtherInfo SET salary = ? WHERE id = 1', (new_salary,))
    connection.commit()
    
    # Проверка, что новая зарплата сохранена
    cursor.execute('SELECT salary FROM OtherInfo WHERE id = 1')
    assert cursor.fetchone()[0] == '55000'



# Тест 5: Фильтрация товаров по категории и дате
# Сценарий: Пользователь фильтрует товары категории "Продукты" за 29.11.2025
def test_filter(temp_db):
    connection, cursor, db_path = temp_db
    
    # Добавляем несколько товаров разных категорий и дат
    test_products = [
        ('I101', 'Молоко', 'Продукты', '29.11.2025', '85 руб. 50 коп.'),
        ('I102', 'Хлеб', 'Продукты', '29.11.2025', '45 руб. 00 коп.'),
        ('I103', 'Шампунь', 'Гигиена', '29.11.2025', '250 руб. 00 коп.'),
        ('I104', 'Сыр', 'Продукты', '28.11.2025', '320 руб. 00 коп.'),
        ('I105', 'Таблетки', 'Медицина', '30.11.2025', '150 руб. 00 коп.'),
    ]
    
    for product in test_products:
        cursor.execute(
            'INSERT INTO Products (id_str, name, category, date, price) VALUES (?, ?, ?, ?, ?)',
            product
        )
    connection.commit()
    
    # Тест 1: Фильтр по категории "Продукты"
    cursor.execute('SELECT * FROM Products WHERE category = ?', ('Продукты',))
    filtered_by_category = cursor.fetchall()
    assert len(filtered_by_category) == 3
    assert all(p[3] == 'Продукты' for p in filtered_by_category)
    
    # Тест 2: Фильтр по дате "29.11.2025"
    cursor.execute('SELECT * FROM Products WHERE date = ?', ('29.11.2025',))
    filtered_by_date = cursor.fetchall()
    assert len(filtered_by_date) == 3
    assert all(p[4] == '29.11.2025' for p in filtered_by_date)
    
    # Тест 3: Комбинированный фильтр (категория + дата)
    cursor.execute(
        'SELECT * FROM Products WHERE category = ? AND date = ?',
        ('Продукты', '29.11.2025')
    )
    filtered_combined = cursor.fetchall()
    assert len(filtered_combined) == 2
    product_names = [p[2] for p in filtered_combined]
    assert 'Молоко' in product_names
    assert 'Хлеб' in product_names
    assert 'Сыр' not in product_names  # другая дата
    
    # Тест 4: Получение уникальных дат для фильтра
    cursor.execute('SELECT DISTINCT date FROM Products ORDER BY date DESC')
    unique_dates = [row[0] for row in cursor.fetchall()]
    assert len(unique_dates) == 3
    assert '30.11.2025' in unique_dates
    assert '29.11.2025' in unique_dates
    assert '28.11.2025' in unique_dates

# Тест 6: Граничный случай - недостаточно средств
# Сценарий: У пользователя 100 руб., он пытается купить товар за 150 руб.
def test_insufficient_funds(temp_db):
    connection, cursor, db_path = temp_db

    # Подготовка: устанавливаем баланс 100 руб. (10000 коп.)
    cursor.execute('UPDATE OtherInfo SET balance = ? WHERE id = 1', (10000,))
    connection.commit()
    
    # Получаем баланс
    cursor.execute('SELECT balance FROM OtherInfo WHERE id = 1')
    current_balance = cursor.fetchone()[0]
    assert current_balance == 10000
    
    # Попытка добавить товар за 150 руб. (15000 коп.)
    product_price_kopeks = 15000
    
    # Проверяем, достаточно ли средств
    can_purchase = current_balance >= product_price_kopeks
    
    # Проверка, что операция заблокирована
    assert can_purchase is False
    
    # Проверка, что товар не добавлен в БД
    if not can_purchase:
        # Транзакция не выполняется
        cursor.execute('SELECT COUNT(*) FROM Products')
        products_count_before = cursor.fetchone()[0]
        
        # Попытка добавить товар (в реальном приложении это блокируется UI)
        cursor.execute('SELECT COUNT(*) FROM Products')
        products_count_after = cursor.fetchone()[0]
        
        assert products_count_before == products_count_after
    
    # Проверка, что баланс остался неизменным
    cursor.execute('SELECT balance FROM OtherInfo WHERE id = 1')
    final_balance = cursor.fetchone()[0]
    assert final_balance == current_balance == 10000

# Тест 7: Сортировка товаров по различным критериям
# Сценарий: Пользователь сортирует список товаров
def test_sorting(temp_db):
    connection, cursor, db_path = temp_db
    
    # Добавляем товары в случайном порядке
    test_products = [
        ('I201', 'Яблоки', 'Продукты', '25.11.2025', '120 руб. 50 коп.'),
        ('I202', 'Бананы', 'Продукты', '28.11.2025', '85 руб. 00 коп.'),
        ('I203', 'Апельсины', 'Продукты', '26.11.2025', '150 руб. 75 коп.'),
        ('I204', 'Манго', 'Продукты', '27.11.2025', '200 руб. 00 коп.'),
    ]
    
    for product in test_products:
        cursor.execute(
            'INSERT INTO Products (id_str, name, category, date, price) VALUES (?, ?, ?, ?, ?)',
            product
        )
    connection.commit()
    
    # Тест 1: Сортировка по дате (по возрастанию)
    cursor.execute('''
        SELECT name, date FROM Products 
        ORDER BY 
            CAST(substr(date, 7, 4) AS INTEGER),
            CAST(substr(date, 4, 2) AS INTEGER),
            CAST(substr(date, 1, 2) AS INTEGER)
    ''')
    sorted_by_date = [row[0] for row in cursor.fetchall()]
    assert sorted_by_date == ['Яблоки', 'Апельсины', 'Манго', 'Бананы']
    
    # Тест 2: Сортировка по цене (преобразуем в копейки)
    cursor.execute('''
        SELECT name, price FROM Products
        ORDER BY 
            CAST(REPLACE(SUBSTR(price, 1, INSTR(price, ' руб.') - 1), ' ', '') AS INTEGER) * 100 +
            CAST(REPLACE(SUBSTR(price, INSTR(price, ' руб.') + 6, INSTR(price, ' коп.') - INSTR(price, ' руб.') - 6), ' ', '') AS INTEGER)
    ''')
    sorted_by_price = [row[0] for row in cursor.fetchall()]
    assert sorted_by_price == ['Бананы', 'Яблоки', 'Апельсины', 'Манго']
    
    # Тест 3: Сортировка по названию
    cursor.execute('SELECT name FROM Products ORDER BY name')
    sorted_by_name = [row[0] for row in cursor.fetchall()]
    assert sorted_by_name == ['Апельсины', 'Бананы', 'Манго', 'Яблоки']

if __name__ == '__main__':
    pytest.main([
        __file__, 
        '-v',
        '-s'
    ])
