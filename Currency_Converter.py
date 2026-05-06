import tkinter as tk
from tkinter import ttk, messagebox
import json
import os
from datetime import datetime
from threading import Thread
import urllib.request
import urllib.error
import ssl

class CurrencyConverter:
    def __init__(self, root):
        self.root = root
        self.root.title("Currency Converter - Конвертер валют")
        self.root.geometry("800x600")
        self.root.resizable(True, True)
        
        # Файлы для хранения данных
        self.history_file = "conversion_history.json"
        self.api_key_file = "api_key.txt"
        
        # API настройки (бесплатный API от exchangerate-api.com)
        self.api_key = self.load_api_key()
        self.base_url = "https://v6.exchangerate-api.com/v6/"
        
        # Данные
        self.currencies = []
        self.history = self.load_history()
        
        # Создание интерфейса
        self.create_widgets()
        
        # Загрузка списка валют
        if self.api_key:
            self.load_currencies()
        else:
            self.status_var.set("Введите API ключ для начала работы")
        
        # Обновление истории
        self.refresh_history()
    
    def load_api_key(self):
        """Загрузка API ключа из файла"""
        if os.path.exists(self.api_key_file):
            try:
                with open(self.api_key_file, 'r') as file:
                    return file.read().strip()
            except:
                return ""
        return ""
    
    def save_api_key(self, api_key):
        """Сохранение API ключа в файл"""
        with open(self.api_key_file, 'w') as file:
            file.write(api_key)
    
    def load_history(self):
        """Загрузка истории из JSON"""
        if os.path.exists(self.history_file):
            try:
                with open(self.history_file, 'r', encoding='utf-8') as file:
                    return json.load(file)
            except:
                return []
        return []
    
    def save_history(self):
        """Сохранение истории в JSON"""
        with open(self.history_file, 'w', encoding='utf-8') as file:
            json.dump(self.history, file, ensure_ascii=False, indent=2)
    
    def create_widgets(self):
        """Создание элементов интерфейса"""
        # Верхняя панель с настройками API
        api_frame = ttk.LabelFrame(self.root, text="Настройки API", padding=10)
        api_frame.pack(fill="x", padx=10, pady=5)
        
        ttk.Label(api_frame, text="API Key:").pack(side="left", padx=5)
        self.api_entry = ttk.Entry(api_frame, width=40, show="*")
        self.api_entry.pack(side="left", padx=5)
        if self.api_key:
            self.api_entry.insert(0, self.api_key)
        
        ttk.Button(api_frame, text="Сохранить API Key", command=self.save_api_settings).pack(side="left", padx=5)
        ttk.Button(api_frame, text="Тест соединения", command=self.test_connection).pack(side="left", padx=5)
        
        # Основной фрейм для конвертации
        main_frame = ttk.LabelFrame(self.root, text="Конвертация валют", padding=10)
        main_frame.pack(fill="x", padx=10, pady=5)
        
        # Поле ввода суммы
        ttk.Label(main_frame, text="Сумма:").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        self.amount_entry = ttk.Entry(main_frame, width=20)
        self.amount_entry.grid(row=0, column=1, padx=5, pady=5)
        
        # Выбор валюты "из"
        ttk.Label(main_frame, text="Из валюты:").grid(row=1, column=0, sticky="w", padx=5, pady=5)
        self.from_currency = ttk.Combobox(main_frame, width=15)
        self.from_currency.grid(row=1, column=1, padx=5, pady=5)
        
        # Выбор валюты "в"
        ttk.Label(main_frame, text="В валюту:").grid(row=2, column=0, sticky="w", padx=5, pady=5)
        self.to_currency = ttk.Combobox(main_frame, width=15)
        self.to_currency.grid(row=2, column=1, padx=5, pady=5)
        
        # Кнопка конвертации
        self.convert_btn = ttk.Button(main_frame, text="🔄 Конвертировать", command=self.convert_currency)
        self.convert_btn.grid(row=3, column=0, columnspan=2, pady=10)
        
        # Результат конвертации
        self.result_var = tk.StringVar()
        self.result_var.set("Результат: ")
        result_label = ttk.Label(main_frame, textvariable=self.result_var, font=('Arial', 12, 'bold'))
        result_label.grid(row=4, column=0, columnspan=2, pady=5)
        
        # Информация о курсе
        self.rate_var = tk.StringVar()
        rate_label = ttk.Label(main_frame, textvariable=self.rate_var, font=('Arial', 10))
        rate_label.grid(row=5, column=0, columnspan=2, pady=5)
        
        # Фрейм для истории
        history_frame = ttk.LabelFrame(self.root, text="История конвертаций", padding=10)
        history_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        # Таблица истории
        columns = ("Дата", "Сумма", "Из", "В", "Результат", "Курс")
        self.history_tree = ttk.Treeview(history_frame, columns=columns, show="headings", height=12)
        
        for col in columns:
            self.history_tree.heading(col, text=col)
            self.history_tree.column(col, width=120)
        
        # Скроллбар
        scrollbar = ttk.Scrollbar(history_frame, orient="vertical", command=self.history_tree.yview)
        self.history_tree.configure(yscrollcommand=scrollbar.set)
        
        self.history_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Кнопки управления историей
        btn_frame = ttk.Frame(self.root)
        btn_frame.pack(fill="x", padx=10, pady=5)
        
        ttk.Button(btn_frame, text="🗑️ Очистить историю", command=self.clear_history).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="💾 Экспорт истории", command=self.export_history).pack(side="left", padx=5)
        
        # Статусная строка
        self.status_var = tk.StringVar()
        self.status_var.set("Готов к работе. Введите API ключ для начала работы.")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, relief="sunken")
        status_bar.pack(fill="x", padx=10, pady=5)
    
    def save_api_settings(self):
        """Сохранение настроек API"""
        api_key = self.api_entry.get().strip()
        if api_key:
            self.save_api_key(api_key)
            self.api_key = api_key
            messagebox.showinfo("Успех", "API ключ сохранен!")
            self.status_var.set("API ключ сохранен. Загружаем список валют...")
            self.load_currencies()
        else:
            messagebox.showwarning("Предупреждение", "Введите API ключ!")
    
    def test_connection(self):
        """Тестирование соединения с API"""
        if not self.api_key:
            messagebox.showwarning("Предупреждение", "Сначала введите API ключ!")
            return
        
        url = f"{self.base_url}{self.api_key}/latest/USD"
        
        def test():
            try:
                # Создаем контекст SSL (игнорируем проверку для простоты)
                context = ssl._create_unverified_context()
                req = urllib.request.Request(url)
                
                with urllib.request.urlopen(req, timeout=10, context=context) as response:
                    if response.status == 200:
                        self.root.after(0, lambda: messagebox.showinfo("Успех", "Соединение с API работает!"))
                    else:
                        self.root.after(0, lambda: messagebox.showerror("Ошибка", f"Ошибка API: {response.status}"))
            except urllib.error.HTTPError as e:
                self.root.after(0, lambda: messagebox.showerror("Ошибка", f"Ошибка HTTP: {e.code}"))
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("Ошибка", f"Не удалось подключиться: {str(e)}"))
        
        Thread(target=test, daemon=True).start()
    
    def load_currencies(self):
        """Загрузка доступных валют"""
        if not self.api_key:
            self.status_var.set("Введите API ключ для загрузки списка валют")
            return
        
        def fetch():
            try:
                url = f"{self.base_url}{self.api_key}/latest/USD"
                context = ssl._create_unverified_context()
                req = urllib.request.Request(url)
                
                with urllib.request.urlopen(req, timeout=10, context=context) as response:
                    data = json.loads(response.read().decode('utf-8'))
                    
                    if data['result'] == 'success':
                        self.currencies = sorted(data['conversion_rates'].keys())
                        
                        # Обновление выпадающих списков
                        self.root.after(0, lambda: self.update_currency_lists())
                        self.root.after(0, lambda: self.status_var.set(f"Загружено {len(self.currencies)} валют"))
                        self.root.after(0, lambda: self.convert_btn.config(state="normal"))
                    else:
                        self.root.after(0, lambda: self.status_var.set("Ошибка загрузки валют"))
            except Exception as e:
                self.root.after(0, lambda: self.status_var.set(f"Ошибка: {str(e)}"))
        
        Thread(target=fetch, daemon=True).start()
    
    def update_currency_lists(self):
        """Обновление списков валют в интерфейсе"""
        self.from_currency['values'] = self.currencies
        self.to_currency['values'] = self.currencies
        
        # Установка значений по умолчанию
        if 'USD' in self.currencies:
            self.from_currency.set('USD')
        if 'EUR' in self.currencies:
            self.to_currency.set('EUR')
        elif len(self.currencies) > 1:
            self.to_currency.set(self.currencies[1])
    
    def convert_currency(self):
        """Конвертация валюты"""
        # Проверка API ключа
        if not self.api_key:
            messagebox.showwarning("Предупреждение", "Введите API ключ в настройках!")
            return
        
        # Проверка суммы
        try:
            amount = float(self.amount_entry.get())
            if amount <= 0:
                messagebox.showwarning("Предупреждение", "Сумма должна быть положительным числом!")
                return
        except ValueError:
            messagebox.showwarning("Предупреждение", "Введите корректную сумму (число)!")
            return
        
        from_curr = self.from_currency.get()
        to_curr = self.to_currency.get()
        
        if not from_curr or not to_curr:
            messagebox.showwarning("Предупреждение", "Выберите валюты!")
            return
        
        # Анимация загрузки
        self.convert_btn.config(text="⏳ Конвертируем...", state="disabled")
        self.status_var.set("Получение курса валют...")
        
        def fetch_rate():
            try:
                url = f"{self.base_url}{self.api_key}/latest/{from_curr}"
                context = ssl._create_unverified_context()
                req = urllib.request.Request(url)
                
                with urllib.request.urlopen(req, timeout=10, context=context) as response:
                    data = json.loads(response.read().decode('utf-8'))
                    
                    if data['result'] == 'success':
                        rate = data['conversion_rates'].get(to_curr)
                        if rate:
                            result = amount * rate
                            
                            # Обновление интерфейса
                            self.root.after(0, lambda: self.result_var.set(f"Результат: {amount:.2f} {from_curr} = {result:.2f} {to_curr}"))
                            self.root.after(0, lambda: self.rate_var.set(f"Курс: 1 {from_curr} = {rate:.4f} {to_curr}"))
                            
                            # Сохранение в историю
                            self.add_to_history(amount, from_curr, to_curr, result, rate)
                            
                            self.root.after(0, lambda: self.status_var.set(f"Конвертация выполнена: {amount:.2f} {from_curr} = {result:.2f} {to_curr}"))
                        else:
                            self.root.after(0, lambda: messagebox.showerror("Ошибка", f"Валюта {to_curr} не найдена!"))
                    else:
                        self.root.after(0, lambda: messagebox.showerror("Ошибка", "Ошибка API!"))
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("Ошибка", f"Ошибка соединения: {str(e)}"))
            finally:
                self.root.after(0, lambda: self.convert_btn.config(text="🔄 Конвертировать", state="normal"))
        
        Thread(target=fetch_rate, daemon=True).start()
    
    def add_to_history(self, amount, from_curr, to_curr, result, rate):
        """Добавление записи в историю"""
        history_entry = {
            'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'amount': amount,
            'from_currency': from_curr,
            'to_currency': to_curr,
            'result': result,
            'rate': rate
        }
        
        self.history.insert(0, history_entry)  # Добавляем в начало
        
        # Ограничиваем историю 100 записями
        if len(self.history) > 100:
            self.history = self.history[:100]
        
        self.save_history()
        self.refresh_history()
    
    def refresh_history(self):
        """Обновление таблицы истории"""
        # Очистка таблицы
        for item in self.history_tree.get_children():
            self.history_tree.delete(item)
        
        # Заполнение таблицы
        for entry in self.history:
            self.history_tree.insert("", "end", values=(
                entry['timestamp'],
                f"{entry['amount']:.2f}",
                entry['from_currency'],
                entry['to_currency'],
                f"{entry['result']:.2f}",
                f"{entry['rate']:.4f}"
            ))
    
    def clear_history(self):
        """Очистка истории"""
        if messagebox.askyesno("Подтверждение", "Вы уверены, что хотите очистить всю историю?"):
            self.history = []
            self.save_history()
            self.refresh_history()
            self.status_var.set("История очищена")
    
    def export_history(self):
        """Экспорт истории в файл"""
        if not self.history:
            messagebox.showwarning("Предупреждение", "Нет данных для экспорта!")
            return
        
        filename = f"currency_history_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        try:
            with open(filename, 'w', encoding='utf-8') as file:
                json.dump(self.history, file, ensure_ascii=False, indent=2)
            messagebox.showinfo("Успех", f"История экспортирована в файл {filename}")
            self.status_var.set(f"История экспортирована: {filename}")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка экспорта: {str(e)}")

# Запуск приложения
if __name__ == "__main__":
    root = tk.Tk()
    app = CurrencyConverter(root)
    root.mainloop()