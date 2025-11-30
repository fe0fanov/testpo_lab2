from tkinter import *
from tkinter import ttk
from datetime import datetime
import sqlite3

# Устанавливаем соединение с базой данных
connection = sqlite3.connect('database.db')
cursor = connection.cursor()

#создаём таблицу Products, если нет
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

#получаем всю информацию из таблицы
cursor.execute('SELECT * FROM Products')
products = cursor.fetchall()

#создаём таблицу OtherInfo, если нет
cursor.execute('''
CREATE TABLE IF NOT EXISTS OtherInfo (
id INTEGER PRIMARY KEY,
salary TEXT NOT NULL,
date_of_salary INT NOT NULL,
balance INT NOT NULL
)
''')

#получаем всю информацию из таблицы
cursor.execute('SELECT * FROM OtherInfo')
id, salary, date_of_salary, balance = cursor.fetchall()[0]

connection.commit()

#константные значения
DAYS_IN_MONTHS = {'Январь': 31, 'Февраль': 28, 'Март': 31, 'Апрель': 30, 'Май': 31, 'Июнь': 30, 'Июль': 31, \
                  'Август': 31, 'Сентябрь': 30, 'Октябрь': 31, 'Ноябрь': 30, 'Декабрь': 31}
NUMBER_OF_MONTH = {1: 'Январь', 2: 'Февраль', 3: 'Март', 4: 'Апрель', 5: 'Май', 6: 'Июнь', 7: 'Июль', \
                   8: 'Август', 9: 'Сентябрь', 10: 'Октябрь', 11: 'Ноябрь', 12: 'Декабрь'}
CATEGORIES = ('Продукты', 'Дом и быт', 'Гигиена', 'Медицина', 'Одежда', 'Образование')

#сегодняшняя дата
today = list(map(int, datetime.now().strftime('%d %m %Y').split()))
today[1] = NUMBER_OF_MONTH[today[1]]


def is_leap_year(year): #проверка високосности года
    if year % 400 == 0 or (year % 4 == 0 and year % 100 != 0):
        return True
    return False


class App: #класс приложения
    def __init__(self, title):
        self.root = Tk()
        self.root.title(title)
        self.root.geometry("850x400")
        self.root.resizable(False, False)
        self.root.iconphoto(False, PhotoImage(file='icon.png'))

        self.attached_category = []
        self.attached_date = []

        self.create_main_window(columns=('name', 'category', 'date', 'price')) #создаём главное окно
        for item in products: #создаём таблицу с товарами
            self.tree.insert('', END, id=item[1], values=(item[2], item[3], item[4], item[5]))
        self.create_adding_window(CATEGORIES) #создаём окно для добавления товаров
        self.updates_dates_for_filter()
        self.root.mainloop()

    def create_main_window(self, columns): #создаём основное окно
        #таблица
        self.table = ttk.Frame()
        self.columns = columns
        self.tree = ttk.Treeview(self.table, columns=self.columns, show='headings', selectmode="extended")
        self.tree.heading('name', text='Название', command=lambda: self.sort_rows(0, False))
        self.tree.heading('category', text='Категория', command=lambda: self.sort_rows(1, False))
        self.tree.heading('date', text='Дата', command=lambda: self.sort_rows(2, False))
        self.tree.heading('price', text='Цена', command=lambda: self.sort_rows(3, False))
        self.tree.grid(column=0, row=0)

        #скролл таблицы
        self.scrollbar = ttk.Scrollbar(self.table, orient=VERTICAL, command=self.tree.yview)
        self.tree.configure(yscroll=self.scrollbar.set)
        self.scrollbar.grid(row=0, column=1, sticky="ns")

        #фрейм для кнопок
        self.buttons = ttk.Frame()

        #Кнопки для баланса и зарплаты
        self.balance = balance
        self.balance_win = ttk.Label(self.buttons, text=f'Баланс: {self.balance // 100} руб. {self.balance % 100} коп.',
                                     font=('Montserrat', 14), foreground='#006400')

        self.salary_frame = ttk.Frame(self.buttons)
        self.text_salary = ttk.Label(self.salary_frame, text='Поступление:', font=('Montserrat', 10))
        self.salary = StringVar(value=salary)
        self.setting_salary = ttk.Entry(self.salary_frame, textvariable=self.salary, validate='all',
                                        validatecommand=(self.buttons.register(self.validate_salary), '%P', '%V'),
                                        width=10)

        self.salary_date_frame = ttk.Frame(self.buttons)
        self.text_salary_day = ttk.Label(self.salary_date_frame, text='День поступлений:', font=('Montserrat', 10))
        self.salary_day = IntVar(value=date_of_salary)
        self.date_salary = ttk.Combobox(self.salary_date_frame, state='readonly', textvariable=self.salary_day,
                                        values=[i for i in range(1, 29)], width=2)
        self.add_money_btn = ttk.Button(self.buttons, text='Пополнить баланс', state='disabled',
                                        command=self.update_balance)

        self.active_add_money_btn(None)


        #Кнопки для работы с товарами
        self.add_btn = ttk.Button(self.buttons, text='Добавить', command=self.add_product)
        self.add_btn_active()
        self.edit_btn = ttk.Button(self.buttons, text='Изменить', state='disabled', command=self.edit_info)
        self.delete_btn = ttk.Button(self.buttons, text='Удалить', command=self.delete_product, state='disabled')

        self.filter_category_label = ttk.Label(self.buttons, text='Категория:', font=('Montserrat', 10))
        self.filter_category_value = StringVar(value='Любая')
        self.filter_category_comb = ttk.Combobox(self.buttons, textvariable=self.filter_category_value,
                                                 values=sum([[val for val in CATEGORIES]], ['Любая']), state='readonly')

        self.filter_date_label = ttk.Label(self.buttons, text='Дата:', font=('Montserrat', 10))
        self.filter_date_value = StringVar(value='Любая')
        self.list_of_dates = ['Любая']
        self.filter_date_comb = ttk.Combobox(self.buttons, textvariable=self.filter_date_value,
                                             values=self.list_of_dates, state='readonly')

        #крепим всё на окно
        self.balance_win.grid(column=5, row=0)
        self.text_salary.grid(column=0, row=0)
        self.setting_salary.grid(column=1, row=0)
        self.salary_frame.grid(column=5, row=1)

        self.text_salary_day.grid(column=0, row=0)
        self.date_salary.grid(column=1, row=0)
        self.salary_date_frame.grid(column=5, row=2)

        self.add_money_btn.grid(column=5, row=3)

        self.add_btn.grid(column=0, row=5)
        self.edit_btn.grid(column=1, row=5)
        self.delete_btn.grid(column=6, row=5)

        self.filter_category_label.grid(column=3, row=4, sticky='w')
        self.filter_category_comb.grid(column=3, row=5)

        self.filter_date_label.grid(column=4, row=4, sticky='w')
        self.filter_date_comb.grid(column=4, row=5)

        #бинды к кнопкам
        self.tree.bind('<<TreeviewSelect>>', self.update_selected_rows)
        self.filter_category_comb.bind('<<ComboboxSelected>>', self.filter_category)
        self.filter_date_comb.bind('<<ComboboxSelected>>', self.filter_date)
        self.date_salary.bind('<<ComboboxSelected>>', self.active_add_money_btn)

        #Крепим основные 2 фрейма
        self.buttons.grid(column=0, row=0, sticky='w')
        self.table.grid(column=0, row=1)

    def update_balance(self): #функция для увеличения баланса при поступлении зп
        self.balance += int(self.salary.get()) * 100
        cursor.execute('UPDATE OtherInfo SET balance = ? WHERE id = 1', (self.balance,))
        self.balance_win['text'] = f'Баланс: {self.balance // 100} руб. {self.balance % 100} коп.'
        self.add_btn_active()
        cursor.execute('UPDATE OtherInfo SET salary = ? WHERE id = 1', (self.salary.get(),))
        connection.commit()

    def active_add_money_btn(self, event): #функция для смены состояния кнопки для пополнения на баланс зарплаты
        if today[0] == self.salary_day.get():
            self.add_money_btn['state'] = 'normal'
        else:
            self.add_money_btn['state'] = 'disabled'
        cursor.execute('UPDATE OtherInfo SET date_of_salary = ? WHERE id = 1', (self.date_salary.get(),))
        connection.commit()

    def validate_salary(self, input, op): #проверка вводимой зарплаты
        try:
            if op == 'focusin' and self.salary.get() == '0':
                self.salary.set('')
                self.setting_salary['textvariable'] = self.salary
            elif op == 'key':
                if input != '':
                    if int(input) > 100_000_000 or int(input) < 0:
                        raise ValueError
            elif op == 'focusout':
                if self.salary.get() == '':
                    self.salary.set('0')
                    self.setting_salary['textvariable'] = self.salary
            return True
        except ValueError:
            return False

    def add_product(self): #функция добавления товара
        self.buttons.grid_forget()
        self.table.grid_forget()

        self.submit_btn['text'] = 'Добавить'

        self.is_new = True

        self.change_days(None)
        self.change_months(None)

        self.adding_window.pack()

    def add_btn_active(self): #изменение состояния кнопки для добавления товара
        if self.balance == 0:
            self.add_btn['state'] = 'disabled'
        else:
            self.add_btn['state'] = 'normal'

    def delete_product(self): #функция для удаления товара
        for item in self.tree.selection():
            rub, kop = self.tree.item(item)['values'][3].replace(' руб. ', '.').replace(' коп.', '').split('.')
            self.balance += int(rub) * 100 + int(kop)
            self.balance_win['text'] = f'Баланс: {self.balance // 100} руб. {self.balance % 100} коп.'
            cursor.execute('UPDATE OtherInfo SET balance = ? WHERE id = 1', (self.balance,))
            self.tree.delete(item)
            cursor.execute('DELETE FROM Products WHERE id_str = ?', (item,))
            connection.commit()
        self.updates_dates_for_filter()
        self.add_btn_active()

    def edit_info(self): #изменение данных о товаре
        self.select = self.tree.selection()[0]
        values = self.tree.item(self.select)['values']
        name = values[0]
        category = values[1]
        day, month, year = values[2].split('.')
        day, year = int(day), int(year)
        month = NUMBER_OF_MONTH[int(month)]
        rub, kop = values[3].replace(' руб. ', ' ').replace(' коп.', '').split()

        self.set_name.insert(0, name)
        self.category.set(category)
        self.year.set(year)
        self.month.set(month)
        self.day.set(day)
        self.rub.set(rub)
        self.kop.set(kop)
        self.submit_btn['text'] = 'Изменить'
        self.submit_btn['state'] = 'normal'

        self.balance += int(self.rub.get()) * 100 + int(self.kop.get())
        cursor.execute('UPDATE OtherInfo SET balance = ? WHERE id = 1', (self.balance,))
        connection.commit()
        self.is_new = False

        self.change_days(None)
        self.change_months(None)

        self.buttons.grid_forget()
        self.table.grid_forget()
        self.adding_window.pack()

    def update_selected_rows(self, event): #изменение состояния кнопок "Изменить" и "Удалить"
        if len(self.tree.selection()) == 1:
            self.delete_btn['state'] = 'normal'
            self.edit_btn['state'] = 'normal'
        elif len(self.tree.selection()) > 1:
            self.edit_btn['state'] = 'disabled'
        else:
            self.delete_btn['state'] = 'disabled'
            self.edit_btn['state'] = 'disabled'

    def create_adding_window(self, categories): #создание окна для добавления/изменения товара
        self.categories = categories
        self.adding_window = ttk.Frame()

        self.label_name = ttk.Label(self.adding_window, text='Название товара', font=('Montserrat', 10))
        self.set_name = ttk.Entry(self.adding_window, validate='all',
                                  validatecommand=(
                                      self.root.register(self.validate_name), '%P'))

        self.category = StringVar(value=self.categories[0])
        self.label_category = ttk.Label(self.adding_window, text='Категория товара', font=('Montserrat', 10))
        self.set_category = ttk.Combobox(self.adding_window, textvariable=self.category, values=self.categories,
                                         state='readonly')

        self.label_date = ttk.Label(self.adding_window, text='Дата покупки', font=('Montserrat', 10))
        self.year = IntVar(value=today[2])
        self.month = StringVar(value=today[1])
        self.day = IntVar(value=today[0])
        self.set_date_year = ttk.Combobox(self.adding_window, textvariable=self.year,
                                          values=[i for i in range(1900, today[2] + 1)], state='readonly')
        self.set_date_month = ttk.Combobox(self.adding_window, textvariable=self.month,
                                           values=list(DAYS_IN_MONTHS.keys()),
                                           state='readonly')
        self.set_date_day = ttk.Combobox(self.adding_window, textvariable=self.day, values=[], state='readonly')

        self.rub = StringVar(value='0')
        self.kop = StringVar(value='0')
        self.label_price = ttk.Label(self.adding_window, text='Цена', font=('Montserrat', 10))

        self.label_rub = ttk.Label(self.adding_window, text='руб.', font=('Montserrat', 10))
        self.set_price_rub = ttk.Entry(self.adding_window, textvariable=self.rub, validate='all',
                                       validatecommand=(self.root.register(self.validate_rub), '%P', '%V'), width=10)

        self.label_kop = ttk.Label(self.adding_window, text='коп.', font=('Montserrat', 10))
        self.set_price_kop = ttk.Entry(self.adding_window, textvariable=self.kop, validate='all',
                                       validatecommand=(self.root.register(self.validate_kop), '%P', '%V'), width=3)

        self.submit_btn = ttk.Button(self.adding_window, text='Добавить', state='disabled', command=self.submit)

        self.back_btn = ttk.Button(self.adding_window, text='Назад', command=self.go_to_main_window)

        self.set_date_month.bind('<<ComboboxSelected>>', self.change_days)
        self.set_date_year.bind('<<ComboboxSelected>>', self.change_months)

        self.label_name.grid(column=0, row=0, columnspan=4)
        self.set_name.grid(column=0, row=1, columnspan=4)

        self.label_category.grid(column=0, row=2, columnspan=4)
        self.set_category.grid(column=0, row=3, columnspan=4)

        self.label_date.grid(column=0, row=4, columnspan=4)
        self.set_date_year.grid(column=0, row=5, columnspan=4)
        self.set_date_month.grid(column=0, row=6, columnspan=4)
        self.set_date_day.grid(column=0, row=7, columnspan=4)

        self.label_price.grid(column=0, row=8, columnspan=4)
        self.set_price_rub.grid(column=0, row=9)
        self.label_rub.grid(column=1, row=9)
        self.set_price_kop.grid(column=2, row=9)
        self.label_kop.grid(column=3, row=9)

        self.submit_btn.grid(column=0, row=10, columnspan=4)
        self.back_btn.grid(column=0, row=11, columnspan=4)

        self.adding_window.pack_forget()

    def change_days(self, event): #изменение количества дней для выбора даты покупки товара
        if self.year.get() == today[2]:
            if self.month.get() == today[1]:
                self.set_date_day['values'] = [i for i in range(1, today[0] + 1)]
            elif self.month.get() == 'Февраль':
                self.set_date_day['values'] = [i for i in
                                               range(1, DAYS_IN_MONTHS['Февраль'] + is_leap_year(self.year.get()) + 1)]
            else:
                self.set_date_day['values'] = [i for i in range(1, DAYS_IN_MONTHS[self.month.get()] + 1)]
        elif self.month.get() == 'Февраль':
            self.set_date_day['values'] = [i for i in
                                           range(1, DAYS_IN_MONTHS['Февраль'] + is_leap_year(self.year.get()) + 1)]
        else:
            self.set_date_day['values'] = [i for i in range(1, DAYS_IN_MONTHS[self.month.get()] + 1)]
        if str(self.day.get()) not in self.set_date_day['values']:
            self.day.set(self.set_date_day['values'][-1])

    def change_months(self, event): #изменение количества месяцев для выбора даты покупки товара
        if self.year.get() == today[2]:
            end = 0
            for i in range(1, 13):
                if NUMBER_OF_MONTH[i] == today[1]:
                    end = i
                    break
            self.set_date_month['values'] = [NUMBER_OF_MONTH[i] for i in range(1, end + 1)]
        else:
            self.set_date_month['values'] = [NUMBER_OF_MONTH[i] for i in range(1, 13)]

        if self.month.get() not in self.set_date_month['values']:
            self.month.set(self.set_date_month['values'][-1])
        self.change_days(None)

    def validate_rub(self, input, op): #проверка вводимых данных для стоимости товара в рублях
        try:
            if set(input) == {'0'}:
                self.submit_active(self.set_name.get(), '0')
            else:
                self.submit_active(self.set_name.get(), input)
            if op == 'focusin' and input == '0':
                self.rub.set('')
                self.set_price_rub['textvariable'] = self.rub
            elif op == 'key':
                if input != '':
                    input = int(input)
            elif op == 'focusout':
                if input == '':
                    self.rub.set('0')
                    self.set_price_rub['textvariable'] = self.rub
                elif int(input) * 100 + int(self.kop.get()) > self.balance:
                    self.rub.set(str(self.balance // 100))
                    self.kop.set(str(self.balance % 100))
                elif set(input) == {'0'}:
                    self.rub.set('0')
                    self.set_price_rub['textvariable'] = self.rub
                elif int(input) > self.balance // 100:
                    self.rub.set(str(self.balance // 100))
                    self.set_price_rub['textvariable'] = self.rub
                elif str(int(input)) != input:
                    self.rub.set(str(int(input)))
                    self.set_price_rub['textvariable'] = self.rub
            return True
        except ValueError:
            return False

    def validate_kop(self, input, op): #проверка вводимых данных для стоимости товара в копейках
        try:
            if op == 'focusin' and input == '0':
                self.kop.set('')
                self.set_price_kop['textvariable'] = self.kop
            elif op == 'key':
                if input != '':
                    input = int(input)
            elif op == 'focusout':
                if input == '':
                    self.kop.set('0')
                    self.set_price_kop['textvariable'] = self.kop
                elif int(input) + int(self.rub.get())*100 > self.balance:
                    self.rub.set(str(self.balance // 100))
                    self.kop.set(str(self.balance % 100))
                elif set(input) == {'0'}:
                    self.kop.set('0')
                    self.set_price_kop['textvariable'] = self.kop
                elif int(input) >= 100:
                    self.kop.set('99')
                    self.set_price_kop['textvariable'] = self.kop
                elif str(int(input)) != input:
                    self.kop.set(str(int(input)))
                    self.set_price_kop['textvariable'] = self.kop
                elif int(self.rub.get()) == self.balance // 100 and int(input) > self.balance % 100:
                    self.kop.set(str(self.balance % 100))
            return True
        except ValueError:
            return False

    def validate_name(self, input): #проверка вводимого имени
        try:
            if not input.isdigit():
                self.submit_active(input, self.set_price_rub.get())
                return True
            return False
        except:
            return False

    def submit_active(self, input_name, input_rub): #смена состояния кнопки для окончательного добавления товара в таблицу
        if len(input_rub) != 0 and (not (input_rub[-1].isdigit())) and input_rub[:-1].isdigit():
            self.submit_btn['state'] = 'normal'
        elif input_name == '' or input_rub == '0' or input_rub == '' or (not (input_rub.isdigit())):
            self.submit_btn['state'] = 'disabled'
        else:
            self.submit_btn['state'] = 'normal'

    def submit(self): #функционал кнопки для итогового добавления товара в таблицу
        month = 0
        for i in range(1, 13):
            if NUMBER_OF_MONTH[i] == self.set_date_month.get():
                month = '0' * (2 - len(str(i))) + str(i)
                break
        if self.is_new:
            self.tree.insert('', 0, values=(
                self.set_name.get(), self.set_category.get(),
                f'{"0" * (2 - len(self.set_date_day.get())) + self.set_date_day.get()}.{month}.{self.set_date_year.get()}',
                f'{self.set_price_rub.get()} руб. {self.set_price_kop.get()} коп.'))
            cursor.execute('INSERT INTO Products (id_str, name, category, date, price) VALUES (?, ?, ?, ?, ?)', (
                self.tree.get_children('')[0], self.set_name.get(), self.set_category.get(),
                f'{"0" * (2 - len(self.set_date_day.get())) + self.set_date_day.get()}.{month}.{self.set_date_year.get()}',
                f'{self.set_price_rub.get()} руб. {self.set_price_kop.get()} коп.'))
            connection.commit()
        else:
            self.tree.item(self.select, values=(
                self.set_name.get(), self.set_category.get(),
                f'{"0" * (2 - len(self.set_date_day.get())) + self.set_date_day.get()}.{month}.{self.set_date_year.get()}',
                f'{self.set_price_rub.get()} руб. {self.set_price_kop.get()} коп.'))
            cursor.execute('UPDATE Products SET name = ?, category = ?, date = ?, price = ? WHERE id_str = ?', (
                self.set_name.get(), self.set_category.get(),
                f'{"0" * (2 - len(self.set_date_day.get())) + self.set_date_day.get()}.{month}.{self.set_date_year.get()}',
                f'{self.set_price_rub.get()} руб. {self.set_price_kop.get()} коп.', self.select))
            connection.commit()
        self.balance -= int(self.set_price_rub.get()) * 100 + int(self.set_price_kop.get())
        cursor.execute('UPDATE OtherInfo SET balance = ? WHERE id = 1', (self.balance,))
        connection.commit()
        self.balance_win['text'] = f'Баланс: {self.balance // 100} руб. {self.balance % 100} коп.'

        self.add_btn_active()
        self.updates_dates_for_filter()
        self.go_to_main_window()

    def go_to_main_window(self): #перерисовка окна на основное
        self.set_name.delete(0, END)
        self.category.set(self.categories[0])
        self.year.set(today[2])
        self.month.set(today[1])
        self.day.set(today[0])
        self.rub.set('0')
        self.kop.set('0')

        self.adding_window.pack_forget()
        self.buttons.grid(column=0, row=0, sticky='w')
        self.table.grid(column=0, row=1)

    def sort_rows(self, col, reverse): #сортировка данных
        self.values_for_sorting = [(self.tree.set(i, col), i) for i in self.tree.get_children('')]
        if col == 2:
            new_values = []
            for i in range(0, len(self.values_for_sorting)):
                day, month, year = map(int, self.values_for_sorting[i][0].split('.'))
                ind = self.values_for_sorting[i][1]
                new_values.append((year, month, day, ind))
            self.values_for_sorting = new_values
        if col == 3:
            new_values = []
            for i in range(0, len(self.values_for_sorting)):
                rub, kop = map(int, self.values_for_sorting[i][0].replace(' руб. ', '.').replace('коп.', '').split('.'))
                ind = self.values_for_sorting[i][1]
                new_values.append((rub, kop, ind))
            self.values_for_sorting = new_values
        self.values_for_sorting.sort(reverse=reverse)
        for index, (*args, i) in enumerate(self.values_for_sorting):
            self.tree.move(i, '', index)
        self.tree.heading(col, command=lambda: self.sort_rows(col, not reverse))

    def filter_category(self, event): #фильтрация по категории
        for i in self.attached_category:
            self.tree.reattach(i, '', END)
        self.attached_category = []

        if self.filter_category_value.get() != 'Любая':
            for i in self.tree.get_children(''):
                if self.tree.set(i, 1) != self.filter_category_value.get():
                    self.tree.detach(i)
                    self.attached_category.append(i)

    def filter_date(self, event): #фильтрация по дате
        for i in self.attached_date:
            self.tree.reattach(i, '', END)
        self.attached_date = []

        if self.filter_date_value.get() != 'Любая':
            for i in self.tree.get_children(''):
                if self.tree.set(i, 2) != self.filter_date_value.get():
                    self.tree.detach(i)
                    self.attached_date.append(i)

    def updates_dates_for_filter(self): #добавление доступных дат для фильтрации
        l = list(set([self.tree.set(i, 2) for i in self.tree.get_children('')]))
        new_l = []
        for date in l:
            day, month, year = map(int, date.split('.'))
            new_l.append((year, month, day))
        new_l.sort(reverse=True)
        l = []
        for date in new_l:
            year, month, day = date
            month = '0' * (2 - len(str(month))) + str(month)
            l.append(f'{day}.{month}.{year}')
        self.list_of_dates = sum([['Любая'], l], [])
        self.filter_date_comb['values'] = self.list_of_dates

if __name__ == '__main__':
    app = App('Мои финансы')
    connection.close()
